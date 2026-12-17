# -*- coding: utf-8 -*-
"""اختبارات المهام الفرعية والتوزيع على الوكلاء (بند 56).

العقد:
- كل فرعية مهمة دائمة كاملة المواصفات: طابور، موافقات لكل خطوة خارجية،
  سجل مآثر، سجل حياة، وتحقق قبل إعلان إكمالها.
- الأب مجمّع لا ينفذ: لا يُنشر له completed إلا بعد تحقق كل الفرقية،
  وفشل فرعية واحدة يُسقط الأب صريحًا بالخطأ.
- تقدم كل وكيل ونتيجته وأخطاؤه ظاهرة عبر subagent.state وparent_status.
"""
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

    def __init__(self, tmp_path):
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
            store_dir=tmp_path / 'orch', queue=self.queue)
        self.role_calls: dict[str, list[str]] = {}
        self.step_results: dict[str, str] = {}
        self.orchestrator.bind_executor(self.default_executor)

    def default_executor(self, step):
        if step.name in self.step_results:
            return self.step_results[step.name]
        return f'done:{step.name}'

    def bind_role(self, role, prefix):
        def role_executor(step):
            self.role_calls.setdefault(role, []).append(str(step.name))
            if step.name in self.step_results:
                return self.step_results[step.name]
            return f'{prefix}:{step.name}'
        self.orchestrator.bind_agent(role, role_executor)

    def approve_all(self):
        for row in self.inbox.list(status='pending'):
            self.inbox.resolve(row['id'], True, 'test approved')

    def events(self, name):
        return [e for e in self.bus.history() if e.name == name]

    def drain(self, limit=5):
        results = []
        while True:
            batch = self.orchestrator.run_pending(limit=limit)
            if not batch:
                break
            results.extend(batch)
            if all(row.get('state') in ('waiting_approval', 'needs_reconciliation')
                   for row in batch):
                break
        return results


def _external_step(name, **extra):
    step = {'name': name, 'external': True, 'permission': 'fs_write',
            'target': 'C:/data/out'}
    step.update(extra)
    return step


def test_parent_completes_only_after_all_children_verified(tmp_path):
    h = Harness(tmp_path)
    handle = h.orchestrator.submit_parent('بناء تقرير', [
        {'goal': 'جمع البيانات', 'steps': [{'name': 'collect'}],
         'agent_role': 'collector'},
        {'goal': 'صياغة التقرير', 'steps': [{'name': 'write'}],
         'agent_role': 'writer'},
    ])
    parent_id = handle['task_id']
    assert len(handle['subtask_ids']) == 2
    # كل فرعية مهمة مستقلة في الطابول مع ربطها بالأب.
    subtask_events = h.events('task.subtask')
    assert {e.payload['parent_id'] for e in subtask_events} == {parent_id}
    assert len(subtask_events) == 2

    results = h.drain()
    assert all(row['state'] == 'completed' and row['verified'] for row in results)

    status = h.orchestrator.parent_status(parent_id)
    assert status['state'] == 'completed' and status['verified'] is True
    assert status['agents']['collector'] == {'total': 1, 'completed': 1,
                                             'failed': 0, 'active': 0}
    assert status['agents']['writer']['completed'] == 1
    assert all(row['state'] == 'completed' and row['verified']
               for row in status['subtasks'])
    # إعلان إكمال الأب بعد تحقق الفرقية — وبسجل حياة محسوم.
    parent_completed = [e for e in h.events('task.completed')
                        if e.payload['task_id'] == parent_id]
    assert parent_completed and parent_completed[0].payload['verified'] is True
    journal = h.lifecycle.events(handle['journal_id'], limit=10)
    assert journal and journal[-1]['state']['phase'] == 'completed'


def test_parent_stays_running_while_child_waits_approval(tmp_path):
    h = Harness(tmp_path)
    handle = h.orchestrator.submit_parent('نشر آمن', [
        {'goal': 'تحضير المحتوى', 'steps': [{'name': 'prepare'}]},
        {'goal': 'رفع الملف', 'steps': [_external_step('upload')]},
    ])
    parent_id = handle['task_id']
    results = h.drain()
    states = {row['state'] for row in results}
    assert 'completed' in states and 'waiting_approval' in states
    # الأب لا يُعلن إكماله والفرعية بانتظار موافقة صريحة.
    status = h.orchestrator.parent_status(parent_id)
    assert status['state'] == 'running'
    assert not [e for e in h.events('task.completed')
                if e.payload['task_id'] == parent_id]

    h.approve_all()
    final = h.orchestrator.run_pending(limit=1)
    assert final[0]['state'] == 'completed' and final[0]['verified'] is True
    status = h.orchestrator.parent_status(parent_id)
    assert status['state'] == 'completed' and status['verified'] is True


def test_child_verification_failure_fails_parent_with_error(tmp_path):
    h = Harness(tmp_path)
    handle = h.orchestrator.submit_parent('مسار حساس', [
        {'goal': 'خطوة سليمة', 'steps': [{'name': 'ok'}]},
        {'goal': 'خطوة فاسدة', 'steps': [{'name': 'empty_result'}]},
    ])
    parent_id = handle['task_id']
    h.step_results['empty_result'] = '   '  # نتيجة فارغة → فشل التحقق
    h.drain()
    status = h.orchestrator.parent_status(parent_id)
    assert status['state'] == 'failed' and status['verified'] is False
    assert status['first_error']
    failed = [e for e in h.events('task.failed') if e.payload['task_id'] == parent_id]
    assert failed and failed[0].payload['error']
    journal = h.lifecycle.events(handle['journal_id'], limit=10)
    assert journal and journal[-1]['state']['phase'] == 'failed'


def test_cancel_parent_cancels_unfinished_children_only(tmp_path):
    h = Harness(tmp_path)
    handle = h.orchestrator.submit_parent('دفعة عمل', [
        {'goal': 'أولى', 'steps': [{'name': 'a1'}]},
        {'goal': 'ثانية', 'steps': [{'name': 'b1'}, {'name': 'b2'}]},
    ])
    parent_id = handle['task_id']
    first = h.orchestrator.run_pending(limit=1)
    assert first[0]['state'] == 'completed'
    child_done = first[0]['task_id']

    outcome = h.orchestrator.cancel(parent_id, reason='توقف مطلوب')
    assert outcome['parent_cancelled'] is True
    assert len(outcome['subtasks']) == 2
    by_id = {row['task_id']: row for row in outcome['subtasks']}
    # المنتهية لا تُمس، والغير منتهية أُلغيت عبر المسار المتدرج.
    assert by_id[child_done].get('runner_cancelled') is False
    other = [row for row in outcome['subtasks'] if row['task_id'] != child_done][0]
    assert other['runner_cancelled'] is True
    status = h.orchestrator.parent_status(parent_id)
    assert status['state'] == 'cancelled' and status['recorded_state'] == 'cancelled'
    cancelled = [e for e in h.events('task.cancelled')
                 if e.payload['task_id'] == parent_id]
    assert cancelled


def test_role_executors_and_agent_state_events(tmp_path):
    h = Harness(tmp_path)
    h.bind_role('writer', 'WROTE')
    h.bind_role('reviewer', 'REVIEWED')
    handle = h.orchestrator.submit_parent('إنتاج وثيقة', [
        {'goal': 'كتابة', 'steps': [{'name': 'draft'}], 'agent_role': 'writer'},
        {'goal': 'مراجعة', 'steps': [{'name': 'check'}], 'agent_role': 'reviewer'},
        {'goal': 'بلا دور', 'steps': [{'name': 'misc'}]},
    ])
    h.drain()
    # كل دور نُفذ بمنفّذه حصريًا.
    assert h.role_calls['writer'] == ['draft']
    assert h.role_calls['reviewer'] == ['check']
    states = [(e.payload['agent_role'], e.payload['state'])
              for e in h.events('subagent.state')]
    assert ('writer', 'running') in states and ('writer', 'completed') in states
    assert ('reviewer', 'completed') in states
    status = h.orchestrator.parent_status(handle['task_id'])
    assert 'unassigned' in status['agents'] and status['agents']['unassigned']['completed'] == 1


def test_failing_role_child_reports_agent_error(tmp_path):
    h = Harness(tmp_path)
    h.bind_role('writer', 'WROTE')
    h.step_results['draft'] = ''  # نتيجة فارغة → فشل تحقق فرعية الكاتب
    handle = h.orchestrator.submit_parent('وثيقة', [
        {'goal': 'كتابة', 'steps': [{'name': 'draft'}], 'agent_role': 'writer'}])
    h.drain()
    failed = [e for e in h.events('subagent.state')
              if e.payload.get('agent_role') == 'writer'
              and e.payload['state'] in ('failed', 'verification_failed')]
    assert failed and failed[0].payload.get('error')
    status = h.orchestrator.parent_status(handle['task_id'])
    assert status['state'] == 'failed'
    assert status['agents']['writer']['failed'] == 1


def test_subtask_crash_recovery_keeps_parent_until_child_verified(tmp_path):
    store = tmp_path / 'app_store'
    effects = tmp_path / 'effects'
    effects.mkdir(parents=True)
    bus = EventBus()
    inbox = ApprovalInbox(bus, PermissionManager())
    first = AgentTaskOrchestrator(
        bus=bus, runner=DurableRunner(bus, store / 'durable'),
        lifecycle=AgentTaskLifecycle(store_path=store / 'lifecycle.sqlite3'),
        approvals=inbox, ledger=EffectLedger(store / 'effects.json'),
        store_dir=store / 'orch', queue=AgentPriorityQueue())

    def crashing_executor(step):
        if step.name == 'risky':
            raise KeyboardInterrupt  # مقاطعة أثناء الخطوة الخارجية
        with open(effects / 'log.txt', 'a', encoding='utf-8') as stream:
            stream.write(step.name + '\n')
        return f'done:{step.name}'

    handle = first.submit_parent('استعادة تحت أب', [
        {'goal': 'فرعية تنهار', 'steps': [_external_step('safe'),
                                          _external_step('risky')],
         'agent_role': 'runner'}])
    parent_id = handle['task_id']
    child_id = handle['subtask_ids'][0]
    first.bind_agent('runner', crashing_executor)
    first.run_pending(limit=1)   # طلبات الموافقة
    for row in inbox.list(status='pending'):
        inbox.resolve(row['id'], True, 'approved')
    with pytest.raises(KeyboardInterrupt):
        first.run_pending(limit=1)
    assert (effects / 'log.txt').read_text(encoding='utf-8').splitlines() == ['safe']

    # === إعادة تشغيل: نسخ جديدة على نفس المخازن ===
    fresh_bus = EventBus()
    fresh_inbox = ApprovalInbox(fresh_bus, PermissionManager())
    fresh = AgentTaskOrchestrator(
        bus=fresh_bus, runner=DurableRunner(EventBus(), store / 'durable'),
        lifecycle=AgentTaskLifecycle(store_path=store / 'lifecycle.sqlite3'),
        approvals=fresh_inbox, ledger=EffectLedger(store / 'effects.json'),
        store_dir=store / 'orch', queue=AgentPriorityQueue())
    summary = fresh.recover()
    # الفرعية استؤفت وأعيدت للطابور؛ الأب ما زال running (لا إعلان مبكر).
    assert [row['task_id'] for row in summary['resumed']] == [child_id]
    assert [row['state'] for row in summary['parents']] == ['running']
    assert fresh.list_parents()[0]['parent_id'] == parent_id
    key = fresh.status(child_id)['meta']['steps'][f'{child_id}-step-2']['key']
    assert summary['unresolved_effects'][0]['key'] == key

    # مصالحة صريحة: الأثر لم يصل القرص → إعادة واحدة مسموحة.
    fresh.resolve_effect(key, applied=False, note='never reached disk')
    fresh.bind_agent('runner', lambda step: (
        f'already:{step.name}' if step.name in
        (effects / 'log.txt').read_text(encoding='utf-8').splitlines()
        else _append_and_return(effects, step)))
    outcome = fresh.run_pending(limit=1)
    assert outcome[0]['state'] == 'waiting_approval'
    pending = fresh._requests_for_task(child_id)
    assert pending and pending[0]['status'] == 'pending'
    fresh_inbox.resolve(pending[0]['id'], True, 're-approved')
    final = fresh.run_pending(limit=1)
    assert final[0]['state'] == 'completed' and final[0]['verified'] is True
    # الفرعية اكتملت موثقة → الأب اكتمل بعد كل الفرقية.
    status = fresh.parent_status(parent_id)
    assert status['state'] == 'completed' and status['verified'] is True
    parent_completed = [e for e in fresh_bus.history()
                        if e.name == 'task.completed' and e.payload['task_id'] == parent_id]
    assert parent_completed and parent_completed[0].payload['verified'] is True
    # الأثر عبر المحاولتين: كل خطوة مرة واحدة بالضبط.
    assert (effects / 'log.txt').read_text(encoding='utf-8').splitlines() == ['safe', 'risky']


def _append_and_return(effects, step):
    with open(effects / 'log.txt', 'a', encoding='utf-8') as stream:
        stream.write(step.name + '\n')
    return f'done:{step.name}'


def test_submit_parent_rolls_back_created_children_on_failure(tmp_path):
    h = Harness(tmp_path)
    with pytest.raises(TaskOrchestratorError):
        h.orchestrator.submit_parent('تراجع ذري', [
            {'goal': 'فرعية سليمة', 'steps': [{'name': 'a'}]},
            # معرّفات خطوات مكررة → يرفضها المشغّل الدائم بعد إنشاء الأولى.
            {'goal': 'فرعية مكسورة',
             'steps': [{'id': 'x', 'name': 'a'}, {'id': 'x', 'name': 'b'}]},
        ])
    # لا أب محفوظ، والفرعية التي أُنشئت قبل الفشل أُلغيت لا ضائعة معلقة.
    assert h.orchestrator.list_parents() == []
    tasks = h.orchestrator.overview()['tasks']
    created = [row for row in tasks if row.get('state') == 'pending']
    assert not created
    cancelled = [row for row in tasks if row.get('state') == 'cancelled']
    assert len(cancelled) == 1


def test_parent_validates_subtasks_and_roles(tmp_path):
    h = Harness(tmp_path)
    with pytest.raises(TaskOrchestratorError):
        h.orchestrator.submit_parent('هدف', [])
    with pytest.raises(TaskOrchestratorError):
        h.orchestrator.submit_parent('هدف', [
            {'goal': 'أ', 'steps': [{'name': 'a'}]}] * 13)
    with pytest.raises(TaskOrchestratorError):
        h.orchestrator.submit_parent('هدف', [
            {'goal': 'أ', 'steps': [{'name': 'a'}], 'agent_role': 'Bad-Role'}])
    with pytest.raises(TaskOrchestratorError):
        h.orchestrator.submit_parent('هدف', [
            {'goal': 'أ', 'steps': []}])
    with pytest.raises(TaskOrchestratorError):
        h.orchestrator.submit('هدف', [{'name': 'a'}], agent_role='Wrong!')
    with pytest.raises(TaskOrchestratorError):
        h.orchestrator.submit('هدف', [{'name': 'a'}], parent_task_id='task-123')
