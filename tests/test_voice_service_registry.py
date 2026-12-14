# -*- coding: utf-8 -*-
"""اختبارات سجل خدمات الصوت المشترك — منع التوليد المزدوج بين مديري VEIO.

كان في VEIO مديران مستقلان لنفس الخدمات (أدوات القدرات وأدوات المحادثة) وكان
من الممكن توليد الخدمة نفسها مرتين. هذه الفحوص الحاكمة تثبت:
- عملية حية واحدة لكل خدمة على مستوى عملية التطبيق، مهما بدأها مدير.
- المالك وحده يوقف ما بدأه — والنتيجة للغير صادقة (not_owned).
- العملية المنتهية تُنظَّف من السجل — بلا حالات وهمية.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
CORE = REPO / 'modules' / 'core'
for p in (str(REPO), str(CORE)):
    if p not in sys.path:
        sys.path.insert(0, p)

from modules.voice.service_registry import REGISTRY, VoiceServiceRegistry  # noqa: E402
from loky_voice_services import VoiceServiceManager  # noqa: E402

SLEEP_CMD = [sys.executable, '-c', 'import time; time.sleep(30)']


@pytest.fixture()
def clean_registry():
    """سجل نظيف قبل كل اختبار — لا تسريب حالة بين الاختبارات."""
    for name in list(REGISTRY.snapshot()):
        REGISTRY._entries.pop(name, None)
    yield REGISTRY
    for name in list(REGISTRY.snapshot()):
        REGISTRY._entries.pop(name, None)


@pytest.fixture()
def managers(monkeypatch, clean_registry):
    monkeypatch.delenv('LOKY_VOICE_GATEWAY_CMD', raising=False)
    monkeypatch.setenv('LOKY_VOICE_GATEWAY_CMD', ' '.join(SLEEP_CMD))
    first = VoiceServiceManager(audit=lambda e, d: None)
    second = VoiceServiceManager(audit=lambda e, d: None)
    yield first, second
    first.stop_all()
    second.stop_all()


def test_registry_register_alive_release_cycle():
    registry = VoiceServiceRegistry()

    class FakeProc:
        pid = 4242

        def poll(self):
            return None

    out = registry.register('gateway', FakeProc(), 'owner_a')
    assert out == {'registered': True, 'pid': 4242, 'owner': 'owner_a'}
    assert registry.alive('gateway') is not None
    assert registry.owner_of('gateway') == 'owner_a'
    assert registry.release('gateway', 'owner_b') is False
    assert registry.alive('gateway') is not None
    assert registry.release('gateway', 'owner_a') is True
    assert registry.alive('gateway') is None
    assert registry.snapshot() == {}


def test_registry_cleans_exited_process():
    registry = VoiceServiceRegistry()

    class ExitedProc:
        pid = 7

        def poll(self):
            return 0

    registry.register('livekit', ExitedProc(), 'owner_a')
    assert registry.alive('livekit') is None
    assert registry.snapshot() == {}


def test_registry_refuses_double_registration(clean_registry):
    class FakeProc:
        def __init__(self, pid):
            self.pid = pid

        def poll(self):
            return None

    clean_registry.register('pipecat', FakeProc(11), 'owner_a')
    out = clean_registry.register('pipecat', FakeProc(22), 'owner_b')
    assert out == {'registered': False, 'pid': 11, 'owner': 'owner_a'}


def test_second_manager_never_spawns_running_service(managers):
    first, second = managers
    started = first.start('gateway')
    assert started['state'] == 'running'
    pid = started['pid']

    again = second.start('gateway')
    assert again['state'] == 'already_running'
    assert again['pid'] == pid


def test_second_manager_sees_running_service_in_status(managers):
    first, second = managers
    started = first.start('gateway')
    st = second.status()
    assert st['gateway']['state'] == 'running'
    assert st['gateway']['pid'] == started['pid']


def test_stop_is_owner_only_and_truthful(managers):
    first, second = managers
    started = first.start('gateway')
    refused = second.stop('gateway')
    assert refused['state'] == 'not_owned'
    assert refused['pid'] == started['pid']
    assert second.status()['gateway']['state'] == 'running'

    stopped = first.stop('gateway')
    assert stopped['state'] == 'stopped'
    deadline = time.time() + 5
    while first._procs.get('gateway') is not None and time.time() < deadline:
        time.sleep(0.05)
    assert second.status()['gateway']['state'] == 'configured'


def test_status_honest_again_after_registry_release(managers):
    first, second = managers
    first.start('gateway')
    first.stop('gateway')
    assert second.status()['gateway']['state'] == 'configured'
    assert REGISTRY.snapshot() == {}
