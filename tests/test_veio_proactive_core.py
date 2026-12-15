# -*- coding: utf-8 -*-
"""اختبارات Proactive Core الدفعة 1: استقبال الأحداث + القاضي + السياسة + البريف."""
from __future__ import annotations

import json

from datetime import datetime, timezone
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

import pytest

from modules.foundation.events import EventBus
from modules.foundation.secrets import scrub_text
from modules.core.veio_proactive_v2 import (DECISIONS, NotificationBudget,
                                            PolicyError, ProactiveJudge,
                                            ProactivePolicy, QuietHours,
                                            build_daily_brief)
from modules.integration.veio_event_intake import (EventIntake, IntakeError,
                                                   normalize_external_event)
import modules.integration.veio_event_intake as event_intake_module


def _event(source='gmail', kind='message.received', text='رسالة جديدة',
           external_id='m-1'):
    return dict(source=source, kind=kind, payload=text, external_id=external_id)


# --- التطبيع -------------------------------------------------------------------

def test_normalize_requires_source_and_kind():
    with pytest.raises(IntakeError):
        normalize_external_event(source='', kind='x', payload='y')
    with pytest.raises(IntakeError):
        normalize_external_event(source='gmail', kind='', payload='y')
    with pytest.raises(IntakeError):
        normalize_external_event(source='bad source!', kind='x', payload='y')


def test_normalize_scrubs_secrets_and_caps_length():
    event = normalize_external_event(
        source='slack', kind='message.received',
        payload=f"hi ghp_{'a' * 36} " + 'x' * 20000)
    assert 'ghp_' not in event['payload_text']
    assert '[redacted token]' in event['payload_text']
    assert len(event['payload_text']) <= 8000 + 40


def test_event_key_is_deterministic():
    a = normalize_external_event(source='gmail', kind='x', payload='same', external_id='7')
    b = normalize_external_event(source='gmail', kind='x', payload='different', external_id='7')
    assert a['event_key'] == b['event_key'] == 'gmail:x:7'
    c = normalize_external_event(source='gmail', kind='x', payload='body only')
    d = normalize_external_event(source='gmail', kind='x', payload='body only')
    assert c['event_key'] == d['event_key']


# --- الاستقبال وإزالة التكرار -----------------------------------------------------

def test_intake_deduplicates_and_publishes_once():
    bus = EventBus()
    seen = []
    bus.subscribe('integration.event_received', lambda e: seen.append(e.payload['event_key']))
    intake = EventIntake(bus)
    first = intake.submit(**_event())
    second = intake.submit(**_event())
    assert first is not None and second is None
    assert intake.rejected_duplicates == 1
    assert len(seen) == 1
    assert intake.is_duplicate(first['event_key'])


def test_intake_requires_bus():
    with pytest.raises(IntakeError):
        EventIntake(None)


def test_intake_persists_seen_keys(tmp_path):
    store = tmp_path / 'seen.json'
    bus = EventBus()
    intake = EventIntake(bus, store_path=store)
    intake.submit(**_event(external_id='persist-1'))
    assert store.exists()
    reopened = EventIntake(bus, store_path=store)
    assert reopened.submit(**_event(external_id='persist-1')) is None
    assert reopened.seen_count() == 1


# --- ساعات الهدوء والميزانية --------------------------------------------------------

def test_quiet_hours_overnight_window():
    quiet = QuietHours(start_hour=23, end_hour=7, enabled=True)
    assert quiet.is_quiet(datetime(2026, 12, 14, 2, 0))
    assert quiet.is_quiet(datetime(2026, 12, 14, 23, 30))
    assert not quiet.is_quiet(datetime(2026, 12, 14, 12, 0))
    assert not QuietHours(enabled=False).is_quiet(datetime(2026, 12, 14, 2, 0))


def test_budget_blocks_after_cap():
    budget = NotificationBudget(max_per_hour=3)
    now = datetime(2026, 12, 14, 10, 0, tzinfo=timezone.utc)
    assert [budget.allow(now) for _ in range(3)] == [True, True, True]
    assert budget.allow(now) is False
    assert budget.used_last_hour(now) == 3
    with pytest.raises(PolicyError):
        NotificationBudget(max_per_hour=0)


# --- القاضي ----------------------------------------------------------------------

def test_judge_high_importance_notifies_and_medium_suggests():
    judge = ProactiveJudge(ProactivePolicy())
    now = datetime(2026, 12, 14, 12, 0)
    high = judge.evaluate(dict(event_key='k1', source='gmail',
                               kind='invoice', payload_text='فاتورة عاجلة',
                               received_at=''), now=now)
    assert high['decision'] == 'notify'
    assert any('importance=high' in r for r in high['reasons'])
    medium = judge.evaluate(dict(event_key='k2', source='github',
                                 kind='review.requested', payload_text='مراجعة PR',
                                 received_at=''), now=now)
    assert medium['decision'] == 'suggest'


def test_judge_respects_allowed_sources():
    policy = ProactivePolicy(allowed_sources=frozenset({'gmail'}))
    judge = ProactiveJudge(policy)
    verdict = judge.evaluate(dict(event_key='k', source='twitter',
                                  kind='mention', payload_text='urgent',
                                  received_at=''))
    assert verdict['decision'] == 'ignore'


def test_judge_defers_to_digest_in_quiet_hours():
    policy = ProactivePolicy(quiet_hours=QuietHours(enabled=False))
    judge = ProactiveJudge(policy)
    now = datetime(2026, 12, 14, 2, 0)
    verdict = judge.evaluate(dict(event_key='k', source='gmail',
                                  kind='deadline', payload_text='موعد نهائي',
                                  received_at=''), now=now)
    assert verdict['decision'] == 'notify'
    policy = ProactivePolicy(quiet_hours=QuietHours(start_hour=1, end_hour=3))
    judge2 = ProactiveJudge(policy)
    verdict2 = judge2.evaluate(dict(event_key='k', source='gmail',
                                    kind='deadline', payload_text='موعد نهائي',
                                    received_at=''), now=now)
    assert verdict2['decision'] == 'digest'
    assert any('quiet hours' in r for r in verdict2['reasons'])


def test_judge_budget_exhaustion_downgrades_to_digest():
    policy = ProactivePolicy(quiet_hours=QuietHours(enabled=False),
                             budget=NotificationBudget(max_per_hour=1))
    judge = ProactiveJudge(policy)
    now = datetime(2026, 12, 14, 10, 0, tzinfo=timezone.utc)
    first = judge.evaluate(dict(event_key='k1', source='gmail',
                                kind='urgent', payload_text='عاجل', received_at=''),
                           now=now)
    second = judge.evaluate(dict(event_key='k2', source='gmail',
                                 kind='urgent', payload_text='عاجل 2', received_at=''),
                            now=now)
    assert first['decision'] == 'notify'
    assert second['decision'] == 'digest'
    assert any('budget' in r for r in second['reasons'])


def test_judge_digest_queue_and_take():
    judge = ProactiveJudge()
    for i in range(3):
        judge.evaluate(dict(event_key=f'k{i}', source='rss',
                            kind='update', payload_text='تحديث عادي',
                            received_at=''))
    assert len(judge.pending_digest) == 3
    taken = judge.take_digest()
    assert len(taken) == 3 and judge.pending_digest == []
    assert judge.take_digest() == []


def test_judge_rejects_malformed_event():
    judge = ProactiveJudge()
    with pytest.raises(PolicyError):
        judge.evaluate({'nope': True})


def test_decisions_vocabulary():
    assert set(DECISIONS) == {'ignore', 'digest', 'notify', 'suggest', 'task'}


# --- البريف اليومي ------------------------------------------------------------------

def test_daily_brief_no_model_calls_and_honest_missing():
    brief = build_daily_brief(brief_id='b1', due_reminders=None,
                              pending_digest=[{'event_key': 'gmail:x:1',
                                               'kind': 'message.received'}],
                              open_approvals=[])
    assert brief['model_calls'] == 0
    assert brief['brief_id'] == 'b1'
    assert 'غير متاح' in brief['text'] or 'مفيش' in brief['text']
    assert brief['items']['tasks'] in (None, [])


def test_daily_brief_scrubs_secret_like_text():
    brief = build_daily_brief(brief_id='b2', due_reminders=None,
                              pending_digest=[{'event_key': f"x:1:{'g' * 10}",
                                               'kind': 'token ghp_' + 'a' * 36}],
                              open_approvals=None)
    assert 'ghp_' not in brief['text']


def test_scrub_import_matches_foundation():
    assert scrub_text('abc') == 'abc'


def test_intake_refreshes_dedupe_index_between_instances(tmp_path):
    store = tmp_path / "seen.json"
    bus_a, bus_b = EventBus(), EventBus()
    published_a, published_b = [], []
    bus_a.subscribe("integration.event_received", lambda event: published_a.append(event.payload["event_key"]))
    bus_b.subscribe("integration.event_received", lambda event: published_b.append(event.payload["event_key"]))
    first = EventIntake(bus_a, store_path=store)
    second = EventIntake(bus_b, store_path=store)

    assert first.submit(**_event(external_id="cross-instance")) is not None
    assert second.submit(**_event(external_id="cross-instance")) is None
    assert len(published_a) == 1
    assert published_b == []
    assert second.seen_count() == 1


def test_intake_rejects_reparse_store_path(tmp_path, monkeypatch):
    store = tmp_path / "seen.json"
    original = event_intake_module.has_reparse_component
    monkeypatch.setattr(
        event_intake_module, "has_reparse_component",
        lambda candidate: Path(candidate) == store or original(candidate),
    )
    with pytest.raises(IntakeError, match="redirected"):
        EventIntake(EventBus(), store_path=store)


def test_intake_rejects_oversized_dedupe_store_during_read(tmp_path, monkeypatch):
    import io

    store = tmp_path / "seen.json"
    store.write_text("{}", encoding="utf-8")
    original = Path.open

    def oversized_open(path, mode="r", *args, **kwargs):
        if Path(path) == store and mode == "rb":
            return io.BytesIO(b" " * (event_intake_module.MAX_SEEN_STORE_BYTES + 1))
        return original(path, mode, *args, **kwargs)

    monkeypatch.setattr(Path, "open", oversized_open)
    with pytest.raises(IntakeError, match="2 MiB"):
        EventIntake(EventBus(), store_path=store)


def test_intake_checkpoint_is_atomic_and_leaves_no_temporary_files(tmp_path):
    store = tmp_path / "seen.json"
    intake = EventIntake(EventBus(), store_path=store)
    accepted = intake.submit(**_event(external_id="atomic"))
    assert accepted is not None
    assert "gmail:message.received:atomic" in json.loads(store.read_text(encoding="utf-8"))
    assert list(store.parent.glob(".seen.json.*.tmp")) == []


def test_intake_concurrent_instances_publish_one_persistent_event(tmp_path):
    store = tmp_path / "seen.json"
    instances = [
        EventIntake(EventBus(), store_path=store)
        for _ in range(8)
    ]
    with ThreadPoolExecutor(max_workers=len(instances)) as pool:
        results = list(pool.map(
            lambda intake: intake.submit(**_event(external_id="concurrent-shared-event")),
            instances,
        ))
    assert sum(result is not None for result in results) == 1
    assert sum(intake.rejected_duplicates for intake in instances) == len(instances) - 1
    assert json.loads(store.read_text(encoding="utf-8")) == {
        "gmail:message.received:concurrent-shared-event": next(
            result["received_at"] for result in results if result is not None
        )
    }


def test_intake_does_not_publish_when_dedupe_checkpoint_fails(tmp_path, monkeypatch):
    store = tmp_path / "seen.json"
    bus = EventBus()
    published = []
    bus.subscribe("integration.event_received", lambda event: published.append(event))
    intake = EventIntake(bus, store_path=store)

    def fail_replace(*_args, **_kwargs):
        raise PermissionError("simulated checkpoint failure")

    monkeypatch.setattr(event_intake_module.os, "replace", fail_replace)
    with pytest.raises(IntakeError, match="checkpoint"):
        intake.submit(**_event(external_id="must-not-publish"))
    assert published == []
    assert intake.seen_count() == 0
    assert not store.exists()
    assert list(tmp_path.glob(".seen.json.*.tmp")) == []


def test_seen_queries_refresh_from_a_shared_persistent_index(tmp_path):
    store = tmp_path / "seen.json"
    first = EventIntake(EventBus(), store_path=store)
    second = EventIntake(EventBus(), store_path=store)
    accepted = first.submit(**_event(external_id="query-refresh"))
    assert accepted is not None
    assert second.seen_count() == 1
    assert second.is_duplicate(accepted["event_key"]) is True
