# -*- coding: utf-8 -*-
"""اختبارات مشغّل المهام الدائم + مضيف الخلفية (checkpoint/retry/استئناف/إيقاف)."""
from __future__ import annotations

import json
import threading
import time
from pathlib import Path

import pytest

from modules.foundation.events import EventBus
from modules.core.veio_durable_runner import (DurableRunner,
                                              DurableRunnerError)
import modules.core.features.veio_durable_runner as durable_runner_module
from modules.host.veio_background_host import (BackgroundHost,
                                               BackgroundHostError)
import modules.host.veio_background_host as background_host_module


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
    task = runner.create_task('استئناف', [
        {'name': 'أ'}, {'name': 'ب', 'idempotency_key': 'resume-step-b'}])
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
    # بروتوكول المصالحة: الخطوة التي كانت running وقت الانهيار تمنع التشغيل
    # تلقائيًا — الإعادة تتطلب تصريحًا صريحًا بضمان التكرار الآمن.
    with pytest.raises(DurableRunnerError, match='reconciliation'):
        fresh.run_task(resumed.id, lambda s: (executed.append(s.name), 'done')[1])
    fresh.run_task(resumed.id, lambda s: (executed.append(s.name), 'done')[1],
                   allow_rerun_running=True)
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
    task = runner.create_task('فاشل', [
        {'name': 'دائمة الفشل', 'idempotency_key': 'timeout-step'}])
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


# --- تحصين التخزين والمصالحة (المرحلة 2) -----------------------------------------------

def test_invalid_task_id_rejected_before_disk(tmp_path):
    runner = _runner(tmp_path)
    for bad in ('../outside', 'a/b', '..', '', '.hidden', 'x..y', 'space id'):
        with pytest.raises(DurableRunnerError):
            runner.resume_task(bad)
    store = tmp_path / 'durable'
    leaked = [p.name for p in store.parent.iterdir() if p.name != 'durable']
    assert leaked == [], 'invalid ids must never touch the disk'


def test_task_path_stays_inside_store(tmp_path):
    runner = _runner(tmp_path)
    task = runner.create_task('هدف', [{'name': 'أ'}])
    runner.run_task(task.id, lambda s: 'ok')
    path = runner._task_path(task.id)
    assert path.parent.resolve() == (tmp_path / 'durable').resolve()
    with pytest.raises(DurableRunnerError):
        runner._task_path('../escape')


def test_persist_failure_blocks_step_and_is_visible(tmp_path, monkeypatch):
    runner = _runner(tmp_path)
    task = runner.create_task('هدف', [{'name': 'أ'}, {'name': 'ب'}])
    executed: list[str] = []

    def fail_tempfile(*_args, **_kwargs):
        raise PermissionError("simulated storage failure")

    monkeypatch.setattr(durable_runner_module.tempfile, "mkstemp", fail_tempfile)
    with pytest.raises(DurableRunnerError, match='checkpoint'):
        runner.run_task(task.id, lambda s: (executed.append(s.name), 'ok')[1])
    assert executed == [], 'a failed checkpoint must block step execution'
    assert any('checkpoint write failed' in line for line in task.log)


def test_pause_and_cancel_survive_restart(tmp_path):
    runner = _runner(tmp_path)
    task = runner.create_task('تحكم', [
        {'name': 'أ', 'idempotency_key': 'pause-step-a'},
        {'name': 'ب'}, {'name': 'ج'}])
    executed: list[str] = []

    def exec_pause_after_first(step):
        executed.append(step.name)
        if len(executed) == 1:
            runner.pause(task.id)
            raise SystemExit('انهيار بعد أول خطوة مع طلب إيقاف')
        return 'ok'

    with pytest.raises(SystemExit):
        runner.run_task(task.id, exec_pause_after_first)
    fresh = _runner(tmp_path)
    resumed = fresh.resume_task(task.id)
    assert resumed.pause_requested is True
    # المصالحة تسبق أي تنفيذ: الخطوة running وقت الانهيار تمنع التشغيل حتى التصريح…
    with pytest.raises(DurableRunnerError, match='reconciliation'):
        fresh.run_task(resumed.id, lambda s: (executed.append(s.name), 'ok')[1])
    # …وبعد التصريح يوقف الإيقاف المطلوب قبل إعادة تنفيذ الخطوة — المصالحة تبقى معلقة.
    fresh.run_task(resumed.id, lambda s: (executed.append(s.name), 'ok')[1],
                   allow_rerun_running=True)
    assert resumed.state == 'pending'
    assert executed == ['أ'], 'pause_requested must stop before re-running the crashed step'
    assert resumed.reconciliation_required, 'pause must not silently consume reconciliation'
    fresh.run_task(resumed.id, lambda s: (executed.append(s.name), 'ok')[1],
                   allow_rerun_running=True)
    assert executed == ['أ', 'أ', 'ب', 'ج']
    assert resumed.state == 'completed'
    assert not resumed.reconciliation_required

    runner2 = _runner(tmp_path / 'c2')
    task2 = runner2.create_task('إلغاء', [
        {'name': 'أ', 'idempotency_key': 'cancel-step-a'}, {'name': 'ب'}])
    executed2: list[str] = []

    def exec_cancel_after_first(step):
        executed2.append(step.name)
        if len(executed2) == 1:
            runner2.cancel(task2.id, 'قرار المالك')
            raise SystemExit('انهيار بعد أول خطوة مع طلب إلغاء')
        return 'ok'

    with pytest.raises(SystemExit):
        runner2.run_task(task2.id, exec_cancel_after_first)
    fresh2 = _runner(tmp_path / 'c2')
    resumed2 = fresh2.resume_task(task2.id)
    assert resumed2.cancel_requested is True
    with pytest.raises(DurableRunnerError, match='reconciliation'):
        fresh2.run_task(resumed2.id, lambda s: (executed2.append(s.name), 'ok')[1])
    fresh2.run_task(resumed2.id, lambda s: (executed2.append(s.name), 'ok')[1],
                    allow_rerun_running=True)
    assert executed2 == ['أ'], 'cancel_requested must survive restart and stop before next step'
    assert resumed2.state == 'cancelled'
    assert resumed2.reconciliation_required, 'cancel must not silently consume reconciliation'


def test_crash_between_effect_and_save_requires_reconciliation(tmp_path):
    runner = _runner(tmp_path)
    task = runner.create_task(
        'أثر خارجي', [{'name': 'دفع', 'idempotency_key': 'pay-1'}])
    effects: list[str] = []

    def effect_then_crash(step):
        effects.append(step.idempotency_key)
        raise SystemExit('انهيار بين تنفيذ الأثر وحفظ نتيجته')

    with pytest.raises(SystemExit):
        runner.run_task(task.id, effect_then_crash)
    assert effects == ['pay-1']

    fresh = _runner(tmp_path)
    resumed = fresh.resume_task(task.id)
    assert resumed.reconciliation_required, 'crash after effect must flag reconciliation'
    with pytest.raises(DurableRunnerError, match='idempotency'):
        fresh.run_task(resumed.id, lambda s: (effects.append('x'), 'ok')[1])
    assert effects == ['pay-1'], 'no silent re-run of an external effect'
    fresh.run_task(resumed.id, lambda s: (effects.append('x'), 'ok')[1],
                   allow_rerun_running=True)
    assert effects == ['pay-1', 'x']
    assert resumed.state == 'completed'
    assert any('executor-declared idempotency' in line for line in resumed.log)


def test_atomic_persist_leaves_no_tmp_files(tmp_path):
    runner = _runner(tmp_path)
    task = runner.create_task('نظافة', [{'name': 'أ'}, {'name': 'ب'}])
    runner.run_task(task.id, lambda s: 'ok')
    leftovers = [p.name for p in (tmp_path / 'durable').iterdir()
                 if p.name.endswith('.tmp')]
    assert leftovers == []


# --- تحصين DurableRunner: تزامن وهوية وحدود التخزين -------------------------------------

def test_run_task_rejects_concurrent_duplicate_execution(tmp_path):
    runner = _runner(tmp_path)
    task = runner.create_task("منع التكرار", [
        {"name": "أثر خارجي", "idempotency_key": "external-effect-1"}
    ])
    entered = threading.Event()
    release = threading.Event()
    calls = []

    def executor(step):
        calls.append(step.idempotency_key)
        entered.set()
        release.wait(3)
        return "done"

    worker = threading.Thread(target=runner.run_task, args=(task.id, executor))
    worker.start()
    try:
        assert entered.wait(2)
        with pytest.raises(DurableRunnerError, match="already executing"):
            runner.run_task(task.id, executor)
    finally:
        release.set()
        worker.join(3)
    assert not worker.is_alive()
    assert calls == ["external-effect-1"]
    assert task.state == "completed"


def test_retry_is_refused_without_a_step_idempotency_key(tmp_path):
    sleeps = []
    runner = _runner(tmp_path, attempts=5, sleep=sleeps.append)
    task = runner.create_task("أثر غير قابل للتكرار", [{"name": "عملية خارجية"}])
    result = runner.run_task(
        task.id,
        lambda step: (_ for _ in ()).throw(ConnectionError("connection dropped after send")),
    )
    assert result.state == "failed"
    assert result.dead_letter is True
    assert result.steps[0].attempts == 1
    assert "idempotency key" in result.steps[0].error
    assert sleeps == []


def test_step_ids_and_nonempty_idempotency_keys_must_be_unique(tmp_path):
    runner = _runner(tmp_path)
    with pytest.raises(DurableRunnerError, match="step IDs"):
        runner.create_task("تكرار المعرف", [
            {"id": "step-1", "name": "أ"},
            {"id": "step-1", "name": "ب"},
        ])
    with pytest.raises(DurableRunnerError, match="idempotency keys"):
        runner.create_task("تكرار المفتاح", [
            {"name": "أ", "idempotency_key": "same-key"},
            {"name": "ب", "idempotency_key": "same-key"},
        ])


def test_step_payload_must_be_bounded_json(tmp_path):
    runner = _runner(tmp_path)
    with pytest.raises(DurableRunnerError, match="byte limit"):
        runner.create_task("حمولة كبيرة", [
            {"name": "أ", "payload": {"blob": "x" * (durable_runner_module.MAX_STEP_PAYLOAD_BYTES + 1)}}
        ])
    with pytest.raises(DurableRunnerError, match="non-finite"):
        runner.create_task("رقم غير صالح", [{"name": "أ", "payload": float("nan")}])


def test_resume_rejects_record_id_mismatch_without_overwriting_other_task(tmp_path):
    runner = _runner(tmp_path)
    store = tmp_path / "durable"
    mismatched = store / "durable-original.json"
    mismatched.write_text(json.dumps({
        "id": "durable-other",
        "goal": "tampered",
        "state": "pending",
        "current_step": 0,
        "steps": [{"id": "s1", "name": "one", "payload": None}],
        "created_at": "now",
        "updated_at": "now",
        "dead_letter": False,
        "cancel_requested": False,
        "pause_requested": False,
        "reconciliation_required": [],
        "log": [],
    }), encoding="utf-8")
    with pytest.raises(DurableRunnerError, match="identity"):
        runner.resume_task("durable-original")
    assert not (store / "durable-other.json").exists()


def test_resume_reads_a_bounded_task_record(tmp_path, monkeypatch):
    import io

    runner = _runner(tmp_path)
    task = runner.create_task("حد الحجم", [{"name": "أ"}])
    path = runner._task_path(task.id)
    original_open = Path.open

    def oversized_open(candidate, mode="r", *args, **kwargs):
        if Path(candidate) == path and mode == "rb":
            return io.BytesIO(b" " * (durable_runner_module.MAX_TASK_FILE_BYTES + 1))
        return original_open(candidate, mode, *args, **kwargs)

    monkeypatch.setattr(Path, "open", oversized_open)
    with pytest.raises(DurableRunnerError, match="2 MiB"):
        runner._read_task_from_disk(task.id)


def test_durable_store_rejects_reparse_root_and_task_file(tmp_path, monkeypatch):
    root = tmp_path / "redirected-store"
    original_guard = durable_runner_module.has_reparse_component
    monkeypatch.setattr(
        durable_runner_module, "has_reparse_component",
        lambda candidate: Path(candidate) == root or original_guard(candidate),
    )
    with pytest.raises(DurableRunnerError, match="redirected"):
        DurableRunner(EventBus(), root)

    monkeypatch.undo()
    runner = _runner(tmp_path)
    task = runner.create_task("ملف محمي", [{"name": "أ"}])
    task_path = runner._task_path(task.id)
    original_guard = durable_runner_module.has_reparse_component
    monkeypatch.setattr(
        durable_runner_module, "has_reparse_component",
        lambda candidate: Path(candidate) == task_path or original_guard(candidate),
    )
    with pytest.raises(DurableRunnerError, match="redirected"):
        runner._read_task_from_disk(task.id)


def test_cancel_during_retry_persists_cancelled_step(tmp_path):
    holder = {}
    task_holder = {}

    def cancel_on_backoff(_delay):
        holder["runner"].cancel(task_holder["task"].id, "owner cancelled during retry")

    runner = _runner(tmp_path, attempts=3, sleep=cancel_on_backoff)
    holder["runner"] = runner
    task = runner.create_task("إلغاء إعادة المحاولة", [
        {"name": "طلب خارجي", "idempotency_key": "retry-cancel-1"}
    ])
    task_holder["task"] = task
    result = runner.run_task(
        task.id,
        lambda step: (_ for _ in ()).throw(ConnectionError("temporary")),
    )
    saved = json.loads(runner._task_path(task.id).read_text(encoding="utf-8"))
    assert result.state == "cancelled"
    assert result.steps[0].status == "cancelled"
    assert saved["state"] == "cancelled"
    assert saved["steps"][0]["status"] == "cancelled"


def test_background_host_counts_reparse_task_files_as_unreadable(tmp_path, monkeypatch):
    host = BackgroundHost(store_dir=tmp_path / "guarded-host")
    task = host.durable.create_task("مهمة محفوظة", [{"name": "أ"}])
    task_path = host.durable._task_path(task.id)
    original_guard = durable_runner_module.has_reparse_component

    def guard(candidate):
        if Path(candidate) == task_path:
            return True
        return original_guard(candidate)

    monkeypatch.setattr(durable_runner_module, "has_reparse_component", guard)
    summary = host.recover_interrupted_tasks()
    assert summary["unreadable"] == 1
    assert summary["resumed"] == []


def test_same_instance_crash_requires_reconciliation_before_retry(tmp_path):
    runner = _runner(tmp_path)
    task = runner.create_task("انقطاع داخل العملية", [
        {"name": "أثر خارجي", "idempotency_key": "same-process-crash-1"}
    ])
    calls = []

    def crash_after_effect(step):
        calls.append(step.idempotency_key)
        raise SystemExit("simulated worker interruption")

    with pytest.raises(SystemExit):
        runner.run_task(task.id, crash_after_effect)

    assert task.state == "pending"
    assert task.reconciliation_required == [task.steps[0].id]
    with pytest.raises(DurableRunnerError, match="idempotency"):
        runner.run_task(task.id, lambda step: calls.append("unsafe"))
    assert calls == ["same-process-crash-1"]

    runner.run_task(
        task.id,
        lambda step: calls.append(step.idempotency_key) or "reconciled",
        allow_rerun_running=True,
    )
    assert task.state == "completed"
    assert calls == ["same-process-crash-1", "same-process-crash-1"]


def test_two_runner_instances_cannot_execute_the_same_task_twice(tmp_path):
    first = _runner(tmp_path)
    task = first.create_task("منع تنفيذ بين عمليتين", [
        {"name": "أثر خارجي", "idempotency_key": "cross-process-effect-1"}
    ])
    second = _runner(tmp_path)
    second_task = second.resume_task(task.id)
    assert second_task.state == "pending"

    entered = threading.Event()
    attempted = threading.Event()
    release = threading.Event()
    calls = []

    def first_executor(step):
        calls.append(("first", step.idempotency_key))
        entered.set()
        release.wait(4)
        return "first completed"

    def second_call():
        attempted.set()
        second.run_task(
            task.id,
            lambda step: calls.append(("second", step.idempotency_key)) or "second completed",
        )

    worker_a = threading.Thread(target=first.run_task, args=(task.id, first_executor))
    worker_b = threading.Thread(target=second_call)
    worker_a.start()
    try:
        assert entered.wait(2)
        worker_b.start()
        assert attempted.wait(2)
        time.sleep(0.15)
        assert calls == [("first", "cross-process-effect-1")]
    finally:
        release.set()
        worker_a.join(4)
        if worker_b.ident is not None:
            worker_b.join(4)

    assert not worker_a.is_alive()
    assert not worker_b.is_alive()
    assert calls == [("first", "cross-process-effect-1")]
    assert task.state == "completed"
    assert second_task.state == "completed"

def test_step_payload_accepts_shared_json_substructures_and_rejects_cycles(tmp_path):
    runner = _runner(tmp_path)
    shared = {"value": "safe"}
    task = runner.create_task("shared payload", [{
        "name": "shared",
        "payload": {"left": shared, "right": shared},
    }])
    saved = json.loads(runner._task_path(task.id).read_text(encoding="utf-8"))
    assert saved["steps"][0]["payload"]["left"] == {"value": "safe"}
    assert saved["steps"][0]["payload"]["right"] == {"value": "safe"}

    circular = []
    circular.append(circular)
    with pytest.raises(DurableRunnerError, match="circular"):
        runner.create_task("circular payload", [{"name": "cycle", "payload": circular}])


def test_create_task_refuses_to_persist_credential_material(tmp_path):
    runner = _runner(tmp_path)
    secret = "ghp_" + "Z" * 28
    with pytest.raises(DurableRunnerError, match="credential-like"):
        runner.create_task("عملية", [{
            "name": "send request",
            "payload": {"authorization": f"Bearer {secret}"},
        }])
    assert list((tmp_path / "durable").glob("*.json")) == []


def test_resume_refuses_legacy_task_with_persisted_credentials(tmp_path):
    runner = _runner(tmp_path)
    task = runner.create_task("legacy task", [{"name": "read"}])
    path = runner._task_path(task.id)
    raw = json.loads(path.read_text(encoding="utf-8"))
    secret = "ghp_" + "Y" * 28
    raw["goal"] = f"legacy api_key={secret}"
    path.write_text(json.dumps(raw), encoding="utf-8")

    reloader = _runner(tmp_path)
    with pytest.raises(DurableRunnerError, match="persisted credentials"):
        reloader.resume_task(task.id)


def test_cancel_reason_is_redacted_before_task_checkpoint(tmp_path):
    runner = _runner(tmp_path)
    task = runner.create_task("cancel", [{"name": "pending"}])
    secret = "AIza" + "B" * 32
    assert runner.cancel(task.id, f"cancelled after api_key={secret}")
    saved = runner._task_path(task.id).read_text(encoding="utf-8")
    assert secret not in saved
    assert "[redacted]" in saved.lower()

def test_checkpoint_rejects_credentials_added_after_task_creation(tmp_path):
    runner = _runner(tmp_path)
    task = runner.create_task("mutable task", [{"name": "safe"}])
    secret = "ghp_" + "X" * 28
    task.steps[0].payload = {"api_key": secret}

    with pytest.raises(DurableRunnerError, match="checkpoint contains credential-like"):
        runner._persist(task)

    saved = json.loads(runner._task_path(task.id).read_text(encoding="utf-8"))
    assert saved["steps"][0]["payload"] is None



@pytest.mark.parametrize("action,expected_state", [
    ("pause", "pending"),
    ("cancel", "cancelled"),
])
def test_ui_control_does_not_deadlock_active_task(tmp_path, action, expected_state):
    runner = _runner(tmp_path)
    task = runner.create_task("تحكم من الواجهة", [
        {"name": "خطوة بطيئة", "idempotency_key": "ui-control-slow-step"},
        {"name": "خطوة لا يجب تنفيذها"},
    ])
    entered = threading.Event()
    release = threading.Event()
    executed = []

    def executor(step):
        executed.append(step.name)
        entered.set()
        release.wait(3)
        return "done"

    worker = threading.Thread(target=runner.run_task, args=(task.id, executor))
    worker.start()
    try:
        assert entered.wait(2)
        result = runner.pause(task.id) if action == "pause" else runner.cancel(task.id, "user control")
        assert result is True
    finally:
        release.set()
        worker.join(3)

    assert not worker.is_alive()
    assert executed == ["خطوة بطيئة"]
    assert task.state == expected_state


def test_background_host_refuses_reparse_store_directory(tmp_path, monkeypatch):
    store = tmp_path / "redirected-host"
    original = background_host_module.has_reparse_component
    monkeypatch.setattr(
        background_host_module, "has_reparse_component",
        lambda candidate: Path(candidate) == store or original(candidate),
    )
    with pytest.raises(BackgroundHostError, match="redirected"):
        BackgroundHost(store_dir=store)


def test_recovery_refuses_reparse_durable_directory_before_enumeration(tmp_path, monkeypatch):
    host = BackgroundHost(store_dir=tmp_path / "host")
    durable_dir = host.durable._store_dir
    original = background_host_module.has_reparse_component
    monkeypatch.setattr(
        background_host_module, "has_reparse_component",
        lambda candidate: Path(candidate) == durable_dir or original(candidate),
    )
    summary = host.recover_interrupted_tasks()
    assert summary["unreadable"] == 1
    assert summary["resumed"] == []


# --- الدفع الفوري واسترداد المنسّق المشترك --------------------------------------------

def test_host_wake_interrupts_long_poll_interval(tmp_path):
    host = BackgroundHost(store_dir=tmp_path, poll_seconds=30.0)
    first_run = threading.Event()
    second_run = threading.Event()

    class _WakeOrchestrator:
        def __init__(self):
            self.calls = 0

        def recover(self):
            return {'resumed': [], 'skipped': 0, 'unreadable': 0,
                    'failed_to_resume': []}

        def run_pending(self, limit=1):
            self.calls += 1
            if self.calls == 1:
                first_run.set()
            elif self.calls >= 2:
                second_run.set()
            return []

    orchestrator = _WakeOrchestrator()
    host.attach_orchestrator(orchestrator)
    host.start()
    try:
        assert first_run.wait(2.0)
        host.wake()
        assert second_run.wait(2.0), 'wake() must not wait for the normal 30-second poll'
        assert not host.stop_requested()
    finally:
        assert host.stop(timeout=3.0)
    assert host.stop_requested()


def test_host_delegates_recovery_to_attached_orchestrator(tmp_path, monkeypatch):
    host = BackgroundHost(store_dir=tmp_path)
    host.durable.create_task('مهمة تحتاج استرداد', [{'name': 'step'}])

    class _RecoveryOrchestrator:
        def __init__(self):
            self.recover_calls = 0

        def recover(self):
            self.recover_calls += 1
            return {'resumed': [{'task_id': 'delegated'}], 'skipped': 2,
                    'unreadable': 0, 'failed_to_resume': []}

        def run_pending(self, limit=1):
            return []

    orchestrator = _RecoveryOrchestrator()

    def _must_not_resume_directly(_task_id):
        raise AssertionError('host and orchestrator must not recover the same runner twice')

    monkeypatch.setattr(host.durable, 'resume_task', _must_not_resume_directly)
    host.attach_orchestrator(orchestrator)
    summary = host.recover_interrupted_tasks()

    assert orchestrator.recover_calls == 1
    assert summary['orchestrator']['resumed'][0]['task_id'] == 'delegated'
    assert summary['skipped'] == 2
