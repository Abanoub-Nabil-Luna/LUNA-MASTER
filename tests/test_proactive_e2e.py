# -*- coding: utf-8 -*-
"""معيار إغلاق المرحلة 1 — الحلقة الكاملة الحقيقية بلا شبكة.

يمشي الحدث في مسار الإنتاج الفعلي: GmailPollSource (fetch محقون) →
register_into_host → host.poll_once() (EventIntake تطبيع + dedup →
ProactiveJudge قرار مُسبَّب → publish proactive.decision) → TaskBoard مرآة،
على ناقل مركزي واحد مع موافقات مركزية فاشلة-المغلق، وسجل تدقيق مرتب،
واستمرار حالة بعد إعادة التشغيل. الشبكة غير موجودة: fetch وهمي يرجع نصًا ثابتًا.
"""
from __future__ import annotations

import json

import pytest

from modules.core.veio_task_board import TaskBoard
from modules.foundation.events import EventBus
from modules.foundation.permissions import PermissionManager
from modules.host.veio_background_host import BackgroundHost
from modules.integration.veio_poll_sources import (GmailPollSource,
                                                   SourceRegistry,
                                                   default_sources,
                                                   register_into_host)


def _fetch_ok(body) -> object:
    text = body if isinstance(body, str) else json.dumps(body)

    def fetch(url, headers, body=None):
        return 200, text
    return fetch


def _bound_host(tmp_path, bus, permissions):
    return BackgroundHost(store_dir=tmp_path / 'bg', bus=bus,
                          permissions=permissions, poll_seconds=3600.0)


def _register_gmail(host, body, external_id=None):
    messages = body.get('messages') if isinstance(body, dict) else None
    if messages is not None and external_id:
        body = dict(body, messages=[dict(messages[0], id=external_id)])
    source = GmailPollSource(fetch=_fetch_ok(body),
                             token_resolver=lambda ref: 'tok',
                             settings={'token_ref': 'ref-1'})
    registry = SourceRegistry()
    registry.register(source)
    assert register_into_host(registry, host) == 1


# --- الحلقة الكاملة ----------------------------------------------------------------

def test_full_chain_source_to_task_board_with_central_permissions(tmp_path):
    bus = EventBus()
    permissions = PermissionManager()
    audit: list[str] = []
    bus.subscribe('*', lambda e: audit.append(e.name))

    host = _bound_host(tmp_path, bus, permissions)
    _register_gmail(host, {'messages': [{'id': 'm1', 'threadId': 't1'}]})
    assert host.poll_sources() == 1

    board = TaskBoard(bus, store_path=tmp_path / 'board.json')
    stats = host.poll_once()
    assert stats['accepted'] == 1 and stats['duplicates'] == 0
    assert sum(stats['decisions'].values()) == 1

    # الدورة الثانية لنفس الحدث: dedup عبر intake المضيف الحقيقي — لا أثر مزدوج
    stats2 = host.poll_once()
    assert stats2['accepted'] == 0 and stats2['duplicates'] == 1

    feed = board.snapshot()['decisions']
    assert len(feed) == 1 and feed[0]['event_key']
    assert feed[0]['decision'] in ('notify', 'suggest', 'digest', 'ignore')

    # الترتيب على الناقل المركزي: استقبال ثم قرار — وسجل التدقيق موثق
    assert 'integration.event_received' in audit
    assert audit.index('integration.event_received') < audit.index('proactive.decision')
    assert host.last_poll_stats == stats2 or host.last_poll_stats['duplicates'] == 1
    assert host.approvals.list(status='pending') == []


def test_chain_urgent_notifies_and_low_defers_to_digest(tmp_path, monkeypatch):
    from datetime import datetime

    from modules.core.veio_proactive_v2 import _now_local

    noon = datetime(2026, 12, 14, 12, 0).astimezone()
    monkeypatch.setattr('modules.core.veio_proactive_v2._now_local', lambda: noon)

    bus = EventBus()
    host = _bound_host(tmp_path, bus, PermissionManager())
    board = TaskBoard(bus)

    _register_gmail(host, {'messages': [{'id': 'a', 'snippet': 'urgent invoice'}]},
                    external_id='urgent-1')
    _register_gmail(host, {'messages': [{'id': 'b', 'snippet': 'رسالة عادية'}]},
                    external_id='low-1')

    stats = host.poll_once()
    assert stats['accepted'] == 2
    assert stats['decisions'] == {'notify': 1, 'digest': 1}

    feed = {row['event_key']: row['decision'] for row in board.snapshot()['decisions']}
    assert sorted(feed.values()) == ['digest', 'notify']


# --- فشل مغلق قبل الإعداد والموافقة ---------------------------------------------------

def test_chain_blocks_unbound_sources_before_any_network(tmp_path):
    bus = EventBus()
    permissions = PermissionManager()
    host = _bound_host(tmp_path, bus, permissions)
    registry = default_sources()
    assert register_into_host(registry, host) == 5

    stats = host.poll_once()
    assert stats == {'accepted': 0, 'duplicates': 0, 'decisions': {}}

    # الحالة صادقة: كل المصادر needs_setup بمفاتيح ناقصة معلنة
    for source in registry.sources():
        status = source.status()
        assert status['status'] == 'needs_setup'
        assert status['missing']

    # بلا موافقة: لا تفويض لأي فعل عبر صندوق المضيف المركزي
    request = host.approvals.submit(action='إرسال بريد', permission='network')
    with pytest.raises(Exception):
        host.approvals.authorize(request.id, action='إرسال بريد')
    assert permissions.approvals.has_valid_approval('network') is False


def test_chain_central_approval_flow_visible_on_board(tmp_path):
    bus = EventBus()
    host = _bound_host(tmp_path, bus, PermissionManager())
    board = TaskBoard(bus)

    request = host.approvals.submit(action='قراءة عنوان من Drive',
                                    permission='network',
                                    target='drive.google.com',
                                    data_summary='اسم ملف فقط')
    assert request.status == 'pending'
    pending = [a for a in host.approvals.list(status='pending') if a['id'] == request.id]
    assert pending and pending[0]['status'] == 'pending'

    # اللوحة تعرضه معلقًا قبل الحل
    on_board = [a for a in board.snapshot()['pending_approvals'] if a.get('request_id') == request.id]
    assert on_board and on_board[0]['status'] == 'pending'

    resolved = host.approvals.resolve(request.id, approved=True, reason='وافق المالك')
    assert resolved['status'] == 'approved'
    authorized = host.approvals.authorize(request.id, action='قراءة عنوان من Drive')
    assert authorized

    # وبعد الحل يخرج من قائمة المعلق على اللوحة (المرآة صادقة مع الحالة)
    assert host.approvals.list(status='pending') == []
    assert not [a for a in board.snapshot()['pending_approvals'] if a.get('request_id') == request.id]


# --- الاستمرار بعد إعادة التشغيل ------------------------------------------------------

def test_chain_state_survives_restart(tmp_path):
    bus = EventBus()
    host = _bound_host(tmp_path, bus, PermissionManager())
    board_store = tmp_path / 'board.json'
    board = TaskBoard(bus, store_path=board_store)

    _register_gmail(host, {'messages': [{'id': 'm1'}]}, external_id='m-restart')
    stats = host.poll_once()
    assert stats['accepted'] == 1
    saved_keys = {row['event_key'] for row in board.snapshot()['decisions']}
    assert len(saved_keys) == 1
    board.close()

    board2 = TaskBoard(bus, store_path=board_store)
    # القرار محفوظ في اللوحة بعد إعادة التشغيل
    feed = {row['event_key'] for row in board2.snapshot()['decisions']}
    assert feed == saved_keys
    # وإعادة نفس الحدث عبر مضيف جديد (نفس مجلد التخزين) تُرفض كتكرار
    host2 = BackgroundHost(store_dir=tmp_path / 'bg', bus=bus,
                           permissions=PermissionManager(), poll_seconds=3600.0)
    _register_gmail(host2, {'messages': [{'id': 'm1'}]}, external_id='m-restart')
    stats2 = host2.poll_once()
    assert stats2['accepted'] == 0 and stats2['duplicates'] == 1
    board2.close()
