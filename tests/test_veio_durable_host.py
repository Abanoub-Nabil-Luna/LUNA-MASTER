# -*- coding: utf-8 -*-
"""اختبارات مشغّل المهام الدائم + مضيف الخلفية (checkpoint/retry/استئناف/إيقاف)."""
from __future__ import annotations

import json
import threading
import time

import pytest

from modules.foundation.events import EventBus
from modules.foundation.permissions import PermissionManager
from modules.core.veio_durable_runner import (DurableRunner,
                                              DurableRunnerError)
from modules.host.veio_background_host import (BackgroundHost,
                                               BackgroundHostError)


def _runner(tmp_path, attempts=3, base=0.01, sleep=lambda s: None):
    return DurableRunner(EventBus(), tmp_path / 'durable',
                         max_attempts=attempts, base_backoff=base, sleep=sleep)


# --- الإنشاء والتخزين ---------------------------------------------------------------

def test_create_task_requires_goal_and_steps(tmp_path):
    runner = _runner(tmp_path)
    with pytest.raises(DurableRunnerError):
        runner.create_task('', [{'name': 'x'}])
    with pytest.raises(DurableRunnerError):
        runner.create_task('هدف', [])
    with pytest.raises(DurableRunnerError):
        runner.create_task('هدف', [{'name': ''}])


def test_completed_task_persisted_to_disk(tmp_path):
    runner = _runner(tmp_path)
    task = runner.create_task('هدف تجريبي', [{'name': 'خطوة 1'}, {'name': 'خطوة 2'}])
    runner.run_task(task.id, lambda step: f'نتيجة {step.name}')
    raw = json.loads((tmp_path / 'durable' / f'{task.id}.json').read_text(encoding='utf-8'))
    assert raw['state'] == 'completed'
    assert all(s['status'] == 'completed' for s in raw['steps'])
    assert raw['steps'][0]['result'] == 'نتيجة خطوة 1'


def test_completed_steps_not_rerun_on_resume(tmp_path):
    runner = _runner(tmp_path)
    task = runner.create_task('استئناف', [{'name': 'أ'}, {'name': 'ب'}])
    executed = []
    crashed = {'ب': False}

    def exec_first_only(step):
        executed.append(step.name)
        if step.name == 'ب' and not crashed['ب']:
            crashed['ب'] = True
            # SystemExit = BaseException: يمر عبر المنفذ كانهيار عملية حقيقي
            raise SystemExit('محاكاة انهيار العملية')
        return 'ok'

    with pytest.raises(SystemExit):
        runner.run_task(task.id, exec_first_only)

    fresh = _runner(tmp_path)
    resumed = fresh.resume_task(task.id)
    assert [s['status'] for s in resumed.to_dict()['steps']] == ['completed', 'running']
    fresh.run_task(resumed.id, lambda s: (executed.append(s.name), 'done')[1])
    assert executed.count('أ') == 1
    assert resumed.state == 'completed'


def test_resume_unknown_task_fails(tmp_path):
    with pytest.raises(DurableRunnerError, match='cannot resume'):
        _runner(tmp_path).resume_task('durable-does-not-exist')


# --- إعادة المحاولة وdead-letter ------------------------------------------------------

def test_temporary_failure_retries_then_succeeds(tmp_path):
    sleeps = []
    runner = _runner(tmp_path, attempts=3, sleep=sleeps.append)
    task = runner.create_task('إعادة محاولة', [{'name': 'هشة', 'idempotency_key': ' fragile-1 '}])
    state = {'n': 0}

    def flaky(step):
        state['n'] += 1
        if state['n'] < 3:
            raise ConnectionError('شبكة مقطوعة')
        return 'نجح'

    runner.run_task(task.id, flaky)
    assert task.state == 'completed'
    assert state['n'] == 3
    assert len(sleeps) == 2  # backoff أُسّي بين المحاولات


def test_permanent_dead_letter_after_max_attempts(tmp_path):
    runner = _runner(tmp_path, attempts=2)
    task = runner.create_task('فاشل', [{'name': 'دائمة الفشل'}])
    runner.run_task(task.id, lambda s: (_ for _ in ()).throw(TimeoutError('انتهى الوقت')))
    assert task.state == 'failed'
    assert task.dead_letter is True
    step = task.steps[0]
    assert step.status == 'failed' and step.attempts == 2
    runner.run_task(task.id, lambda s: 'لا يجب أن يُنفذ')
    assert task.state == 'failed' and task.steps[0].attempts == 2


def test_final_error_fails_fast_without_retry(tmp_path):
    sleeps = []
    runner = _runner(tmp_path, attempts=5, sleep=sleeps.append)
    task = runner.create_task('نهائي', [{'name': 'خطأ برمجي'}])
    runner.run_task(task.id, lambda s: (_ for _ in ()).throw(ValueError('مدخل غير صالح')))
    assert task.steps[0].attempts == 1
    assert sleeps == []


# --- pause/cancel ---------------------------------------------------------------------

def test_pause_stops_between_steps_and_resume_completes(tmp_path):
    runner = _runner(tmp_path)
    task = runner.create_task('طويل', [{'name': '1'}, {'name': '2'}, {'name': '3'}])
    reached = []

    def exec_two_then_pause(step):
        reached.append(step.name)
        if len(reached) == 2:
            runner.pause(task.id)
        return 'ok'

    runner.run_task(task.id, exec_two_then_pause)
    assert reached == ['1', '2']
    assert task.state == 'pending'
    runner.pause(task.id)  # إعادة الإيقاف تُسَلِّح العلم مجددًا — يبقى متوقفًا
    runner.run_task(task.id, lambda s: 'ok')
    assert reached == ['1', '2'] and task.state == 'pending'
    runner.run_task(task.id, lambda s: 'ok')
    assert task.state == 'completed'


def test_cancel_prevents_further_steps(tmp_path):
    runner = _runner(tmp_path)
    task = runner.create_task('إلغاء', [{'name': '1'}, {'name': '2'}])
    reached = []

    def exec_then_cancel(step):
        reached.append(step.name)
        runner.cancel(task.id, reason='المستخدم طلب')
        return 'ok'

    runner.run_task(task.id, exec_then_cancel)
    assert reached == ['1']
    assert task.state == 'cancelled'


def test_events_emitted_through_bus(tmp_path):
    events = []
    bus = EventBus()
    bus.subscribe('durable.task_updated', lambda e: events.append(e.payload['state']))
    runner = DurableRunner(bus, tmp_path / 'durable', max_attempts=1,
                           base_backoff=0.01, sleep=lambda s: None)
    task = runner.create_task('أحداث', [{'name': '1'}])
    runner.run_task(task.id, lambda s: 'ok')
    assert events[0] == 'pending' and events[-1] == 'completed'


# --- مضيف الخلفية ----------------------------------------------------------------------

class _FlakySource:
    def __init__(self):
        self.n = 0

    def __call__(self):
        self.n += 1
        if self.n == 1:
            raise ConnectionError('مصدر معطل مؤقتًا')
        return [{'source': 'gmail', 'kind': 'message.received',
                 'payload': 'رسالة مهمة', 'external_id': 'm-9'}]


def test_host_poll_once_dedups_and_decides(tmp_path):
    host = BackgroundHost(store_dir=tmp_path)
    source = _FlakySource()
    host.register_poll_source('gmail-poll', source)
    stats1 = host.poll_once()
    assert stats1['accepted'] == 0  # المرة الأولى فشل المصدر — مرصود لا صامت
    stats2 = host.poll_once()
    assert stats2['accepted'] == 1
    assert stats2['decisions'].get('digest') == 1 or stats2['decisions'].get('notify') == 1
    stats3 = host.poll_once()
    assert stats3['duplicates'] == 1 and stats3['accepted'] == 0
    assert host.decisions_log


def test_host_stop_and_restart(tmp_path):
    host = BackgroundHost(store_dir=tmp_path, poll_seconds=1.0)
    host.register_poll_source('reminders', list)
    host.start()
    time.sleep(0.3)
    assert host.stop(timeout=3.0) is True
    host.start()  # إعادة تشغيل آمنة
    assert host.stop(timeout=3.0) is True


def test_host_daily_brief_uses_injected_sources_only(tmp_path):
    host = BackgroundHost(store_dir=tmp_path)
    host.register_poll_source('reminders', lambda: [{'content': 'اجتماع الساعة 5', 'due': '2026-12-15'}])
    brief = host.issue_daily_brief(brief_id='test-brief')
    assert brief['brief_id'] == 'test-brief'
    assert brief['model_calls'] == 0
    assert host.briefs_issued == ['test-brief']


def test_host_requires_valid_poll_seconds(tmp_path):
    with pytest.raises(BackgroundHostError):
        BackgroundHost(store_dir=tmp_path, poll_seconds=0.1)
    with pytest.raises(BackgroundHostError):
        BackgroundHost(store_dir=tmp_path, poll_seconds=99999)


def test_host_thread_safety_register_during_poll(tmp_path):
    host = BackgroundHost(store_dir=tmp_path)
    stop_flag = threading.Event()

    def churn():
        for i in range(30):
            host.register_poll_source(f's{i}', list)
            time.sleep(0.001)
        stop_flag.set()

    worker = threading.Thread(target=churn)
    worker.start()
    while not stop_flag.is_set():
        host.poll_once()
    worker.join()
    assert host.poll_sources() == 30
