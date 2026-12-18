# -*- coding: utf-8 -*-
"""اختبارات منسّق مهام الوكلاء: الطابور ← الموافقات ← التنفيذ ← التحقق ← الإلغاء."""
from __future__ import annotations

import pytest

from modules.core.agents.agent_priority_queue import AgentPriorityQueue
from modules.core.agents.agent_task_lifecycle import AgentTaskLifecycle
from modules.core.agents.luna_effect_ledger import EffectLedger
from modules.core.agents.luna_task_orchestrator import (AgentTaskOrchestrator,
                                                        TaskOrchestratorError)
from modules.core.features.veio_durable_runner import DurableRunner
from modules.core.safety.veio_approval_inbox import ApprovalInbox
from modules.foundation.events import EventBus
from modules.foundation.permissions import PermissionManager


class Harness:
    """تركيبة كاملة على مخزن مؤقت — نفس تركيبة التشغيل الحقيقية."""

    def __init__(self, tmp_path, *, verifier=None, executor=None):
        self.bus = EventBus()
        self.permissions = PermissionManager()
        self.inbox = ApprovalInbox(self.bus, self.permissions)
        self.runner = DurableRunner(self.bus, tmp_path / 'durable')
        self.lifecycle = AgentTaskLifecycle(store_path=tmp_path / 'lifecycle.sqlite3')
        self.ledger = EffectLedger(tmp_path / 'effects.json')
        self.queue = AgentPriorityQueue()
        self.orchestrator = AgentTaskOrchestrator(
            bus=self.bus, runner=self.runner, lifecycle=self.lifecycle,
            approvals=self.inbox, ledger=self.ledger,
            store_dir=tmp_path / 'orch', queue=self.queue, verifier=verifier)
        self.executor_calls: list[str] = []
        self._executor = executor
        self.orchestrator.bind_executor(self.executor)

    def executor(self, step):
        self.executor_calls.append(str(step.id))
        if self._executor is not None:
            return self._executor(step)
        return f'done:{step.name}'

    def approve_all(self):
        for row in self.inbox.list(status='pending'):
            self.inbox.resolve(row['id'], True, 'test approved')

    def deny_all(self):
        for row in self.inbox.list(status='pending'):
            self.inbox.resolve(row['id'], False, 'test denied')

    def events(self, name):
        return [e for e in self.bus.history() if e.name == name]


def _external_step(name, **extra):
    step = {'name': name, 'external': True, 'permission': 'fs_write',
            'target': 'C:/data/out'}
    step.update(extra)
    return step


def test_submit_requires_goal_steps_and_priority(tmp_path):
    h = Harness(tmp_path)
    with pytest.raises(TaskOrchestratorError):
        h.orchestrator.submit('', [{'name': 's1'}])
    with pytest.raises(TaskOrchestratorError):
        h.orchestrator.submit('هدف', [])
    with pytest.raises(TaskOrchestratorError):
        h.orchestrator.submit('هدف', [{'name': 's1'}], priority=0)
    with pytest.raises(TaskOrchestratorError):
        h.orchestrator.submit('هدف', [{'name': 's1'}], priority=99)


def test_external_step_requires_concrete_permission(tmp_path):
    h = Harness(tmp_path)
    with pytest.raises(TaskOrchestratorError):
        h.orchestrator.submit('هدف', [_external_step('s1', permission='none')])
    with pytest.raises(TaskOrchestratorError):
        h.orchestrator.submit('هدف', [_external_step('s1', permission='network?')])


def test_internal_task_runs_and_completes_with_verification(tmp_path):
    h = Harness(tmp_path)
    handle = h.orchestrator.submit('حساب داخلي', [
        {'name': 's1'}, {'name': 's2'}], priority=2)
    results = h.orchestrator.run_pending(limit=1)
    assert len(results) == 1
    outcome = results[0]
    assert outcome['state'] == 'completed' and outcome['verified'] is True
    assert h.executor_calls == [f"{handle['task_id']}-step-1",
                                f"{handle['task_id']}-step-2"]
    completed = h.events('task.completed')
    assert len(completed) == 1 and completed[0].payload['verified'] is True
    verification = h.events('task.verification')
    assert verification and verification[0].payload['passed'] is True
    status = h.orchestrator.status(handle['task_id'])
    assert status['durable']['state'] == 'completed'
    assert status['journal_id'] == handle['journal_id']
    assert any(ev['event'] == 'task.completed' for ev in status['journal_events'])


def test_external_step_is_blocked_until_explicit_approval(tmp_path):
    """لا تنفيذ لإجراء خارجي بلا صلاحية وموافقة مركزية مستهلكة."""
    h = Harness(tmp_path)
    handle = h.orchestrator.submit('اكتب ملفًا', [_external_step('s1')])
    tid = handle['task_id']
    results = h.orchestrator.run_pending(limit=1)
    assert results[0]['state'] == 'waiting_approval'
    assert results[0]['ran'] is False
    assert h.executor_calls == []
    needs = h.events('task.needs_approval')
    assert needs and needs[0].payload['task_id'] == tid
    requested = h.events('task.permission')
    assert requested and requested[0].payload['decision'] == 'requested'
    # المهمة الدائمة ما زالت pending — لم تُفقد ولم تُنفَّذ.
    assert h.orchestrator.status(tid)['durable']['state'] == 'pending'
    h.approve_all()
    results = h.orchestrator.run_pending(limit=1)
    assert results[0]['state'] == 'completed' and results[0]['verified'] is True
    assert len(h.executor_calls) == 1
    decisions = [e.payload['decision'] for e in h.events('task.permission')]
    assert decisions == ['requested', 'consumed']
    assert h.inbox.list(status='pending') == []
    assert h.inbox.list(status='consumed')[0]['source'] == f'task:{tid}:{tid}-step-1'


def test_denied_approval_cancels_task_and_blocks_journal(tmp_path):
    h = Harness(tmp_path)
    handle = h.orchestrator.submit('عمل حساس', [_external_step('s1')])
    tid = handle['task_id']
    assert h.orchestrator.run_pending(limit=1)[0]['state'] == 'waiting_approval'
    h.deny_all()
    results = h.orchestrator.run_pending(limit=1)
    assert results[0]['state'] == 'denied'
    assert h.executor_calls == []
    cancelled = h.events('task.cancelled')
    assert cancelled and cancelled[-1].payload['reason'] == 'ApprovalDenied'
    assert h.orchestrator.status(tid)['durable']['state'] == 'cancelled'
    lifecycle = h.orchestrator.status(tid)['journal_events']
    assert any(ev['event'] == 'task.approval_requested' for ev in lifecycle)


def test_verification_failure_refuses_to_announce_completion(tmp_path):
    """الإنهاء لا يُعلن قبل التحقق من المخرجات الفعلية — فشل التحقق = فشل معلن."""
    def bad_verifier(task, meta):
        return False, 'الملف الناتج غير موجود'

    h = Harness(tmp_path, verifier=bad_verifier)
    handle = h.orchestrator.submit('مهمة', [{'name': 's1'}])
    results = h.orchestrator.run_pending(limit=1)
    assert results[0]['state'] == 'verification_failed'
    assert results[0]['verified'] is False
    assert h.events('task.completed') == []
    failed = h.events('task.failed')
    assert failed and 'VerificationFailed' in failed[0].payload['error']
    assert h.orchestrator.status(handle['task_id'])['durable']['state'] == 'completed'
    journal = h.orchestrator.status(handle['task_id'])['journal_events']
    assert any(ev['event'] == 'task.failed' for ev in journal)


def test_default_verifier_rejects_empty_internal_results(tmp_path):
    h = Harness(tmp_path, executor=lambda step: '')
    h.orchestrator.submit('مهمة', [{'name': 's1'}])
    results = h.orchestrator.run_pending(limit=1)
    assert results[0]['state'] == 'verification_failed'
    assert 'empty result' in results[0]['reason']


def test_committed_effect_is_never_executed_twice(tmp_path):
    """مفتاح idempotency مشترك: الأثر المطبق يُعاد استخدام نتائجه بلا تنفيذ ثانٍ."""
    h = Harness(tmp_path)
    h.orchestrator.submit('الأولى', [_external_step('s1', idempotency_key='ext-shared-1')])
    assert h.orchestrator.run_pending(limit=1)[0]['state'] == 'waiting_approval'
    h.approve_all()
    first = h.orchestrator.run_pending(limit=1)
    assert first[0]['state'] == 'completed'
    assert len(h.executor_calls) == 1
    handle2 = h.orchestrator.submit(
        'الثانية بنفس الأثر', [_external_step('s1', idempotency_key='ext-shared-1')])
    second = h.orchestrator.run_pending(limit=1)
    assert second[0]['state'] == 'completed'
    assert second[0]['verified'] is True
    assert len(h.executor_calls) == 1  # لا تنفيذ مزدوج للأثر نفسه
    assert h.orchestrator.status(handle2['task_id'])['durable']['state'] == 'completed'


def test_unresolved_effect_blocks_execution_until_explicit_reconciliation(tmp_path):
    h = Harness(tmp_path)
    handle = h.orchestrator.submit('مهمة', [_external_step('s1')])
    tid = handle['task_id']
    # محاكاة أثر غير محسوم بعد (انهيار بين الأثر والـcheckpoint) قبل أي موافقة.
    spec_key = h.orchestrator.status(tid)['meta']['steps'][f'{tid}-step-1']['key']
    h.ledger.record_attempt(spec_key, task_id=tid, step_id=f'{tid}-step-1')
    results = h.orchestrator.run_pending(limit=1)
    assert results[0]['state'] == 'needs_reconciliation'
    assert h.executor_calls == []
    flagged = h.events('task.needs_reconciliation')
    assert flagged and flagged[0].payload['key'] == spec_key
    assert flagged[0].payload['step_id'] == f'{tid}-step-1'
    # مصالحة صريحة: الأثر لم يطبق → يسمح بإعادة واحدة.
    h.orchestrator.resolve_effect(spec_key, applied=False, note='لم يصل القرص')
    assert h.orchestrator.run_pending(limit=1)[0]['state'] == 'waiting_approval'
    h.approve_all()
    final = h.orchestrator.run_pending(limit=1)
    assert final[0]['state'] == 'completed' and final[0]['verified'] is True
    assert len(h.executor_calls) == 1


def test_cooperative_cancel_during_run_cascades_all_layers(tmp_path):
    h = Harness(tmp_path)

    def executor(step):
        h.orchestrator.cancel(step.id.split('-step-')[0], 'طلب المستخدم')
        return f'done:{step.name}'

    h._executor = executor
    handle = h.orchestrator.submit('مهمة طويلة', [
        {'name': 's1'}, {'name': 's2'}, {'name': 's3'}])
    tid = handle['task_id']
    results = h.orchestrator.run_pending(limit=1)
    assert results[0]['state'] == 'cancelled'
    assert h.orchestrator.status(tid)['durable']['state'] == 'cancelled'
    assert h.events('task.completed') == []
    journal = h.orchestrator.status(tid)['journal_events']
    assert any(ev['event'] == 'task.cancelled' for ev in journal)


def test_cancelled_queue_item_never_reaches_execution(tmp_path):
    h = Harness(tmp_path)
    handle = h.orchestrator.submit('مهمة', [{'name': 's1'}])
    result = h.orchestrator.cancel(handle['task_id'], 'تغيير رأي')
    assert result['queue_cancelled'] is True and result['runner_cancelled'] is True
    assert h.orchestrator.run_pending(limit=3) == []
    assert h.executor_calls == []
    assert h.orchestrator.status(handle['task_id'])['durable']['state'] == 'cancelled'


def test_queue_full_is_recoverable_not_silent(tmp_path):
    h = Harness(tmp_path)
    small = AgentPriorityQueue(max_size=2)
    small.enqueue('unrelated-1', 5)
    small.enqueue('unrelated-2', 5)
    h.orchestrator._queue = small
    with pytest.raises(TaskOrchestratorError):
        h.orchestrator.submit('مهمة', [{'name': 's1'}])
    # المهمة بقيت على القرص — recover() يعيد ربطها بالطابور لاحقًا.


def test_execute_task_unknown_id_fails_explicitly(tmp_path):
    h = Harness(tmp_path)
    with pytest.raises(TaskOrchestratorError):
        h.orchestrator.execute_task('orch-does-not-exist')


def test_executor_must_be_bound_before_queue_drain(tmp_path):
    h = Harness(tmp_path)
    h.orchestrator._default_executor = None
    handle = h.orchestrator.submit('مهمة', [{'name': 's1'}])
    results = h.orchestrator.run_pending(limit=1)
    assert results[0]['state'] == 'error'
    assert 'executor' in results[0]['reason']
    # بعد الربط الصريح تعمل المهمة التالية طبيعيًا.
    h.orchestrator.bind_executor(h.executor)
    h.orchestrator.submit('مهمة أخرى', [{'name': 's1'}])
    assert h.orchestrator.run_pending(limit=1)[0]['state'] == 'completed'


def test_priority_queue_order_is_respected_by_run_pending(tmp_path):
    h = Harness(tmp_path)
    low = h.orchestrator.submit('منخفضة', [{'name': 's1'}], priority=9)
    high = h.orchestrator.submit('عالية', [{'name': 's1'}], priority=1)
    assert h.queue.pending_ids()[0] == high['task_id']
    drained = h.orchestrator.run_pending(limit=2)
    assert drained[0]['task_id'] == high['task_id']
    assert drained[1]['task_id'] == low['task_id']


def test_recovery_rebuilds_state_and_reenqueues_without_executing(tmp_path):
    """بعد إعادة التشغيل: الحالة تُبنى من القرص والمعلق يعود للطابور بلا تنفيذ."""
    h = Harness(tmp_path)
    done = h.orchestrator.submit('منتهية', [{'name': 's1'}], priority=1)
    pending = h.orchestrator.submit('معلقة', [{'name': 's1'}], priority=9)
    h.orchestrator.run_pending(limit=1)  # تسحب الأعلى أولوية (منتهية) وتنفذها
    assert h.orchestrator.status(done['task_id'])['durable']['state'] == 'completed'

    from modules.core.features.veio_durable_runner import DurableRunner as DR
    from modules.core.agents.agent_priority_queue import AgentPriorityQueue as Q
    fresh = Harness(tmp_path)
    # نفس المخازن على القرص، ونسخ جديدة من المكونات — محاكاة إعادة تشغيل.
    fresh.runner = DR(fresh.bus, tmp_path / 'durable')
    fresh.queue = Q()
    fresh.orchestrator = AgentTaskOrchestrator(
        bus=fresh.bus, runner=fresh.runner, lifecycle=fresh.lifecycle,
        approvals=fresh.inbox, ledger=fresh.ledger,
        store_dir=tmp_path / 'orch', queue=fresh.queue)
    summary = fresh.orchestrator.recover()
    resumed_ids = [row['task_id'] for row in summary['resumed']]
    assert done['task_id'] not in resumed_ids          # المنتهية تُخطى
    assert pending['task_id'] in resumed_ids           # المعلقة استؤنفت
    assert pending['task_id'] in summary['reenqueued'] # وعادت الطابور
    recovered_events = fresh.events('task.recovered')
    assert any(e.payload['task_id'] == pending['task_id'] for e in recovered_events)
    assert fresh.executor_calls == []  # الاسترداد لا ينفذ خطوات
    # الدفع الفعلي يحدث الآن بقرار الطبقة التشغيلية فقط.
    fresh.orchestrator.bind_executor(fresh.executor)
    results = fresh.orchestrator.run_pending(limit=1)
    assert results and results[0]['task_id'] == pending['task_id']
    assert results[0]['state'] == 'completed'


def test_overview_reports_queue_and_unresolved(tmp_path):
    h = Harness(tmp_path)
    h.orchestrator.submit('مهمة', [{'name': 's1'}])
    overview = h.orchestrator.overview()
    assert overview['queue']['depth'] == 1
    assert overview['unresolved_effects'] == 0
    assert len(overview['tasks']) == 1


def test_recovery_finalizes_completed_checkpoint_without_rerunning_executor(tmp_path):
    """Crash after the runner checkpoint but before orchestrator verification is recoverable."""
    original = Harness(tmp_path)
    handle = original.orchestrator.submit(
        'تحقق بعد الاستعادة',
        [{'name': 'prepare result'}],
    )

    # Simulate the crash window: DurableRunner persisted completion, but the
    # orchestrator did not yet publish verification or persist last_outcome.
    original.runner.run_task(
        handle['task_id'],
        lambda step: f'recovered-result:{step.name}',
    )
    assert original.runner.get(handle['task_id'])['state'] == 'completed'
    assert original.events('task.completed') == []

    fresh = Harness(tmp_path)
    from modules.core.features.veio_durable_runner import DurableRunner as DR
    from modules.core.agents.agent_priority_queue import AgentPriorityQueue as Q

    fresh.runner = DR(fresh.bus, tmp_path / 'durable')
    fresh.queue = Q()
    fresh.orchestrator = AgentTaskOrchestrator(
        bus=fresh.bus,
        runner=fresh.runner,
        lifecycle=fresh.lifecycle,
        approvals=fresh.inbox,
        ledger=fresh.ledger,
        store_dir=tmp_path / 'orch',
        queue=fresh.queue,
    )

    summary = fresh.orchestrator.recover()

    assert summary['finalized'] == [{
        'task_id': handle['task_id'],
        'state': 'completed',
        'verified': True,
    }]
    assert fresh.events('task.verification')
    assert fresh.events('task.verification')[0].payload['passed'] is True
    assert len(fresh.events('task.completed')) == 1
    assert fresh.executor_calls == []
    assert fresh.orchestrator.status(handle['task_id'])['meta']['last_outcome']['verified'] is True
    recovered_status = fresh.orchestrator.status(handle['task_id'])
    assert recovered_status['durable']['state'] == 'completed'
    assert recovered_status['durable']['steps'][0]['result'] == (
        'recovered-result:prepare result'
    )
