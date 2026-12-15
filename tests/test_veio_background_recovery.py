# -*- coding: utf-8 -*-
"""اختبارات استرداد المهام الدائمة بعد إعادة التشغيل + إشعار الفشل + Brief الانتباه."""
from __future__ import annotations

import time

import pytest

from modules.foundation.events import EventBus
from modules.core.veio_durable_runner import DurableRunner
from modules.host.veio_background_host import BackgroundHost


def _host(tmp_path, **kwargs):
    return BackgroundHost(store_dir=tmp_path / 'host', poll_seconds=2.0, **kwargs)


def _seed_crashed_running_task(store_dir):
    """يحاكي مهمة كانت running وقت انهيار الكمبيوتر (خطوة ثانية running)."""
    runner = DurableRunner(EventBus(), store_dir)
    task = runner.create_task('تنزيلات', [{'name': 'أ'}, {'name': 'ب'}, {'name': 'ج'}])
    task.state = 'running'
    task.current_step = 1
    task.steps[0].status = 'completed'
    task.steps[1].status = 'running'
    runner._persist(task)
    return task.id


def test_recovery_resumes_interrupted_task_and_flags_reconciliation(tmp_path):
    durable_dir = tmp_path / 'host' / 'durable'
    task_id = _seed_crashed_running_task(durable_dir)
    host = _host(tmp_path)
    summary = host.recover_interrupted_tasks()
    assert [row['task_id'] for row in summary['resumed']] == [task_id]
    row = summary['resumed'][0]
    assert row['state'] == 'running'
    assert row['reconciliation_required'], 'crashed running step must need reconciliation'
    assert summary['skipped'] == 0
    recovered = host.durable.get(task_id)
    assert recovered is not None
    assert recovered['steps'][0]['status'] == 'completed'


def test_recovery_skips_completed_and_counts_unreadable(tmp_path):
    durable_dir = tmp_path / 'host' / 'durable'
    runner = DurableRunner(EventBus(), durable_dir)
    done = runner.create_task('منتهية', [{'name': 'أ'}])
    runner.run_task(done.id, lambda s: 'ok')
    (durable_dir / 'garbage.json').write_text('{not json', encoding='utf-8')
    host = _host(tmp_path)
    summary = host.recover_interrupted_tasks()
    assert summary['resumed'] == []
    assert summary['skipped'] == 1
    assert summary['unreadable'] == 1


def test_recovery_without_store_is_a_noop(tmp_path):
    host = _host(tmp_path)
    assert host.recover_interrupted_tasks() == {
        'resumed': [], 'skipped': 0, 'unreadable': 0, 'failed_to_resume': []}


def test_run_forever_recovers_once_on_startup(tmp_path):
    durable_dir = tmp_path / 'host' / 'durable'
    task_id = _seed_crashed_running_task(durable_dir)
    host = _host(tmp_path)
    seen = []
    host.bus.subscribe('durable.recovered', lambda event: seen.append(event.payload))
    host.start()
    try:
        deadline = time.monotonic() + 5.0
        while not seen and time.monotonic() < deadline:
            time.sleep(0.05)
        assert seen and seen[0]['resumed'] == 1
        recovered = host.durable.get(task_id)
        assert recovered is not None
        time.sleep(0.2)
        seen.clear()
        deadline = time.monotonic() + 1.5
        while time.monotonic() < deadline and not seen:
            time.sleep(0.05)
        assert seen == [], 'recovery must run once per host lifetime, not every cycle'
    finally:
        host.stop(timeout=3.0)


def test_failed_task_emits_durable_task_failed(tmp_path):
    host = _host(tmp_path)
    seen = []
    host.bus.subscribe('durable.task_failed', lambda event: seen.append(event.payload))
    task = host.durable.create_task('هشّة', [{'name': 'أ'}])
    host.durable.run_task(task.id, lambda s: (_ for _ in ()).throw(RuntimeError('شبكة')))
    assert len(seen) == 1
    payload = seen[0]
    assert payload['task_id'] == task.id
    assert payload['dead_letter'] is True
    assert 'شبكة' in payload['error']


def test_brief_lists_failed_and_dead_letter_tasks_only(tmp_path):
    host = _host(tmp_path)
    failed = host.durable.create_task('فاشلة', [{'name': 'أ'}])
    host.durable.run_task(failed.id, lambda s: (_ for _ in ()).throw(RuntimeError('x')))
    brief = host.issue_daily_brief()
    assert 'مهمة متعثرة' in brief['text']
    assert failed.id[:80] in brief['text']

    healthy = host.durable.create_task('سليمة', [{'name': 'أ'}])
    host.durable.run_task(healthy.id, lambda s: 'ok')
    brief2 = host.issue_daily_brief()
    assert brief2['text'].count('مهمة متعثرة') == 1, 'completed task must not appear'


def test_unregister_poll_source_stops_monitoring(tmp_path):
    host = _host(tmp_path)
    calls = []
    host.register_poll_source('news', lambda: calls.append(1) or [])
    assert host.poll_sources() == 1
    assert host.unregister_poll_source('news') is True
    assert host.poll_sources() == 0
    assert host.unregister_poll_source('news') is False
    host.poll_once()
    assert calls == [], 'unregistered source must not be polled'


def test_register_rejects_bad_source_and_unregister_unknown(tmp_path):
    host = _host(tmp_path)
    with pytest.raises(Exception):
        host.register_poll_source('', lambda: [])
    with pytest.raises(Exception):
        host.register_poll_source('x', 'not-callable')
    assert host.unregister_poll_source('never-registered') is False


def test_store_dir_accepts_plain_string_path(tmp_path):
    host = BackgroundHost(store_dir=str(tmp_path / 'host_str'), poll_seconds=2.0)
    summary = host.recover_interrupted_tasks()
    assert isinstance(summary, dict)
    assert (tmp_path / 'host_str' / 'durable').exists()
