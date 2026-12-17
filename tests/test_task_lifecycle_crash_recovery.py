# -*- coding: utf-8 -*-
"""اختبار الانهيار الحقيقي: إغلاق التطبيق أثناء مهمة ← إعادة تشغيل ← استعادة بلا تنفيذ مزدوج.

السيناريو (بند دورة حياة المهام):
1. **عملية منفصلة حقيقية** تُنشئ مهمة بخطوتين خارجيتين وتبدأ التنفيذ، وتنهار
   بـ `os._exit(9)` بعد تطبيق أثر الخطوة الثانية وقبل كتابة checkpoint
   اكتمالها — نفس نافذة الخطر في انهيار التطبيق الفعلي.
2. **إعادة تشغيل كاملة**: نسخ جديدة من كل المكونات على نفس المخازن على القرص.
3. المطالبة: الخطوة المنتهية لا تُعاد، الأثر غير المحسوم لا يُنفَّذ تلقائيًا،
   المصالحة الصريحة تُغلق الحالة، والمهمة تكتمل والتحقق ناجح — وأثر الخطوة
   الثانية منفَّذ **مرة واحدة فقط** عبر العمليتين.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from modules.core.agents.agent_priority_queue import AgentPriorityQueue
from modules.core.agents.agent_task_lifecycle import AgentTaskLifecycle
from modules.core.agents.luna_effect_ledger import (STATE_ATTEMPTED,
                                                    STATE_COMMITTED,
                                                    EffectLedger)
from modules.core.agents.luna_task_orchestrator import AgentTaskOrchestrator
from modules.core.features.veio_durable_runner import DurableRunner
from modules.core.safety.veio_approval_inbox import ApprovalInbox
from modules.foundation.events import EventBus
from modules.foundation.permissions import PermissionManager

CHILD_SCRIPT = r'''
import os, sys
from pathlib import Path
store = Path(sys.argv[1]); effects = Path(sys.argv[2])

from modules.foundation.events import EventBus
from modules.foundation.permissions import PermissionManager
from modules.core.safety.veio_approval_inbox import ApprovalInbox
from modules.core.features.veio_durable_runner import DurableRunner
from modules.core.agents.agent_priority_queue import AgentPriorityQueue
from modules.core.agents.agent_task_lifecycle import AgentTaskLifecycle
from modules.core.agents.luna_effect_ledger import EffectLedger
from modules.core.agents.luna_task_orchestrator import AgentTaskOrchestrator

bus = EventBus(); perms = PermissionManager(); inbox = ApprovalInbox(bus, perms)
runner = DurableRunner(bus, store / 'durable')
lifecycle = AgentTaskLifecycle(store_path=store / 'lifecycle.sqlite3')
ledger = EffectLedger(store / 'effects.json')
orch = AgentTaskOrchestrator(
    bus=bus, runner=runner, lifecycle=lifecycle, approvals=inbox,
    ledger=ledger, store_dir=store / 'orch', queue=AgentPriorityQueue())

def executor(step):
    with open(effects / 'log.txt', 'a', encoding='utf-8') as stream:
        stream.write(step.name + '\n')
    if step.name == 'step2':
        os._exit(9)  # انهيار حقيقي: بعد الأثر وقبل checkpoint الاكتمال
    return 'done:' + step.name

orch.bind_executor(executor)
orch.submit('مهمة الانهيار', [
    {'name': 'step1', 'external': True, 'permission': 'fs_write', 'target': 'x'},
    {'name': 'step2', 'external': True, 'permission': 'fs_write', 'target': 'x'},
])
orch.run_pending(limit=1)  # الدورة 1: طلبات الموافقة فقط — لا تنفيذ
for row in inbox.list(status='pending'):
    inbox.resolve(row['id'], True, 'approved before crash')
orch.run_pending(limit=1)  # الدورة 2: تنفيذ step1 ثم الانهيار أثناء step2
print('UNREACHABLE')
'''


def _read_durable_task(store: Path, task_id: str) -> dict:
    raw = (store / 'durable' / f'{task_id}.json').read_bytes()
    return json.loads(raw.decode('utf-8'))


def _effect_lines(effects: Path) -> list[str]:
    return (effects / 'log.txt').read_text(encoding='utf-8').splitlines()


def _run_child(store: Path, effects: Path) -> subprocess.CompletedProcess:
    repo_root = Path(__file__).resolve().parents[1]
    store.mkdir(parents=True, exist_ok=True)
    script = store / 'crash_child.py'
    script.write_text(CHILD_SCRIPT, encoding='utf-8')
    env = dict(os.environ)
    env['PYTHONPATH'] = os.pathsep.join(
        [str(repo_root), str(repo_root / 'modules/core'), env.get('PYTHONPATH', '')]).rstrip(os.pathsep)
    return subprocess.run(
        [sys.executable, '-X', 'utf8', str(script), str(store), str(effects)],
        capture_output=True, text=True, timeout=180, env=env, cwd=str(repo_root))


def test_app_crash_during_task_then_restart_recovers_without_double_execution(tmp_path):
    store = tmp_path / 'app_store'
    effects = tmp_path / 'effects'
    effects.mkdir(parents=True)

    # === المرحلة 1: العملية الأولى تنهار أثناء تنفيذ المهمة ===
    child = _run_child(store, effects)
    assert child.returncode == 9, (
        f'child did not crash as designed: rc={child.returncode}\n'
        f'stdout={child.stdout[-2000:]}\nstderr={child.stderr[-2000:]}')
    assert _effect_lines(effects) == ['step1', 'step2']

    meta_files = sorted((store / 'orch' / 'meta').glob('*.json'))
    assert len(meta_files) == 1
    meta = json.loads(meta_files[0].read_text(encoding='utf-8'))
    task_id = meta['task_id']

    saved = _read_durable_task(store, task_id)
    assert saved['state'] == 'running'          # انهارت أثناء التنفيذ
    assert saved['steps'][0]['status'] == 'completed'
    assert saved['steps'][1]['status'] == 'running'  # الأثر طُبق والcheckpoint لم يُكتب

    # سجل المآثر: step1 مقفول، step2 غير محسوم.
    ledger_before = json.loads((store / 'effects.json').read_text(encoding='utf-8'))
    keys = meta['steps']
    assert ledger_before['records'][keys[f'{task_id}-step-1']['key']]['state'] == STATE_COMMITTED
    assert ledger_before['records'][keys[f'{task_id}-step-2']['key']]['state'] == STATE_ATTEMPTED

    # === المرحلة 2: إعادة تشغيل كاملة — نسخ جديدة من كل المكونات ===
    bus = EventBus()
    permissions = PermissionManager()
    approvals = ApprovalInbox(bus, permissions)
    runner = DurableRunner(bus, store / 'durable')
    lifecycle = AgentTaskLifecycle(store_path=store / 'lifecycle.sqlite3')
    ledger = EffectLedger(store / 'effects.json')
    queue = AgentPriorityQueue()
    orchestrator = AgentTaskOrchestrator(
        bus=bus, runner=runner, lifecycle=lifecycle, approvals=approvals,
        ledger=ledger, store_dir=store / 'orch', queue=queue)

    summary = orchestrator.recover()
    assert [row['task_id'] for row in summary['resumed']] == [task_id]
    resumed = summary['resumed'][0]
    assert resumed['reconciliation_required'] == [f'{task_id}-step-2']
    assert summary['reenqueued'] == [task_id]
    assert summary['unresolved_effects'] == [
        {'key': keys[f'{task_id}-step-2']['key'], 'task_id': task_id, 'step_id': f'{task_id}-step-2'}]
    board_events = [event for event in bus.history() if event.name == 'task.recovered']
    assert board_events and board_events[0].payload['task_id'] == task_id
    # سجل الحياة القديم وُسم interrupted عند فتح المخزن (نهاية أمينة للمحاولة القديمة).
    old_journal = lifecycle.events(resumed['previous_journal_id'], limit=5)
    assert any(ev['event'] == 'task.interrupted' for ev in old_journal)

    # === المرحلة 3: الأثر غير المحسوم لا يُنفَّذ تلقائيًا — مصالحة صريحة أولًا ===
    orchestrator.bind_executor(lambda step: 'MUST-NOT-RUN')
    outcome = orchestrator.run_pending(limit=1)
    assert outcome[0]['state'] == 'needs_reconciliation'
    assert _effect_lines(effects) == ['step1', 'step2']  # لا تنفيذ جديد

    # إثبات خارجي: ملف الأثر موجود فعلًا → يُغلق كمطبق بلا إعادة تنفيذ.
    orchestrator.resolve_effect(
        keys[f'{task_id}-step-2']['key'], applied=True,
        result_text='verified: effect file exists on disk',
        note='reconciliation after crash')

    # === المرحلة 4: إكمال المهمة بمنفّذ حقيقي — الأثر لا يتكرر ===
    def idempotent_executor(step):
        if step.name in _effect_lines(effects):
            return f'already-applied:{step.name}'  # idempotent: يكتشف الأثر السابق
        with open(effects / 'log.txt', 'a', encoding='utf-8') as stream:
            stream.write(step.name + '\n')
        return f'done:{step.name}'

    orchestrator.bind_executor(idempotent_executor)
    final = orchestrator.run_pending(limit=1)
    assert final[0]['state'] == 'completed' and final[0]['verified'] is True
    # الأثران عبر العمليتين: كل خطوة مرة واحدة بالضبط — لا تنفيذ مزدوج.
    assert _effect_lines(effects) == ['step1', 'step2']

    completed = _read_durable_task(store, task_id)
    assert completed['state'] == 'completed'
    # نتيجة الخطوة المعاد تسويتها تأتي من قرار المصالحة الموثق في سجل المآثر —
    # المنفّذ لم يُستدعَ لخطوة أثرها مقفول (الحماية قبل أي تنفيذ).
    assert completed['steps'][1]['result'] == 'verified: effect file exists on disk'

    # سجل الحياة الجديد يكمل حتى الإتمام موثقًا بالتحقق.
    new_journal = lifecycle.events(resumed['journal_id'], limit=50)
    assert any(ev['event'] == 'task.completed' for ev in new_journal)
    last_state = new_journal[-1]['state']
    assert last_state['phase'] == 'completed' and last_state['verification'] == 'verified'

    status = orchestrator.status(task_id)
    assert status['durable']['state'] == 'completed'
    assert all(row['state'] == STATE_COMMITTED for row in status['effects'])
    assert orchestrator.overview()['unresolved_effects'] == 0


def test_inprocess_crash_between_effect_and_checkpoint_needs_reconciliation(tmp_path):
    """انهيار داخل العملية (BaseException): المهمة تعود pending والأثر غير محسوم."""
    store = tmp_path / 'app_store'
    effects = tmp_path / 'effects'
    effects.mkdir(parents=True)
    bus = EventBus()
    permissions = PermissionManager()
    approvals = ApprovalInbox(bus, permissions)
    runner = DurableRunner(bus, store / 'durable')
    lifecycle = AgentTaskLifecycle(store_path=store / 'lifecycle.sqlite3')
    ledger = EffectLedger(store / 'effects.json')
    queue = AgentPriorityQueue()
    first = AgentTaskOrchestrator(
        bus=bus, runner=runner, lifecycle=lifecycle, approvals=approvals,
        ledger=ledger, store_dir=store / 'orch', queue=queue)

    def crashing_executor(step):
        if step.name == 's2':
            raise KeyboardInterrupt  # مقاطعة قسرية أثناء الخطوة (بلا أثر مطبق)
        with open(effects / 'log.txt', 'a', encoding='utf-8') as stream:
            stream.write(step.name + '\n')
        return f'done:{step.name}'

    handle = first.submit('مهمة المقاطعة', [
        {'name': 's1', 'external': True, 'permission': 'fs_write'},
        {'name': 's2', 'external': True, 'permission': 'fs_write'}])
    tid = handle['task_id']
    first.bind_executor(crashing_executor)
    first.run_pending(limit=1)   # طلبات الموافقة
    for row in approvals.list(status='pending'):
        approvals.resolve(row['id'], True, 'approved')
    with pytest.raises(KeyboardInterrupt):
        first.run_pending(limit=1)  # s1 يكتمل ثم المقاطعة أثناء s2
    assert _effect_lines(effects) == ['s1']

    keys = first.status(tid)['meta']['steps']
    assert ledger.outcome(keys[f'{tid}-step-2']['key'])['state'] == STATE_ATTEMPTED

    # === إعادة تشغيل: نسخ جديدة على نفس المخازن ===
    fresh_approvals = ApprovalInbox(EventBus(), PermissionManager())
    fresh = AgentTaskOrchestrator(
        bus=EventBus(), runner=DurableRunner(EventBus(), store / 'durable'),
        lifecycle=AgentTaskLifecycle(store_path=store / 'lifecycle.sqlite3'),
        approvals=fresh_approvals,
        ledger=EffectLedger(store / 'effects.json'),
        store_dir=store / 'orch', queue=AgentPriorityQueue())
    summary = fresh.recover()
    assert [row['task_id'] for row in summary['resumed']] == [tid]
    assert summary['resumed'][0]['reconciliation_required'] == [f'{tid}-step-2']
    assert summary['unresolved_effects'][0]['key'] == keys[f'{tid}-step-2']['key']

    # الأثر لم يطبق فعليًا → مصالحة صريحة تسمح بإعادة واحدة.
    fresh.resolve_effect(keys[f'{tid}-step-2']['key'], applied=False, note='never reached disk')

    def completing_executor(step):
        if step.name in _effect_lines(effects):
            return f'already-applied:{step.name}'
        with open(effects / 'log.txt', 'a', encoding='utf-8') as stream:
            stream.write(step.name + '\n')
        return f'done:{step.name}'

    fresh.bind_executor(completing_executor)
    assert fresh.run_pending(limit=1)[0]['state'] == 'waiting_approval'
    # موافقة جديدة حية بعد المصالحة (المنحة القديمة استُهلكت قبل الانهيار) —
    # الصندوق في الذاكرة لكل نسخة، فالطلب الجديد يُحسم عبر صندوق النسخة الجديدة.
    fresh_bus_pending = fresh._requests_for_task(tid)
    assert fresh_bus_pending and fresh_bus_pending[0]['status'] == 'pending'
    fresh_approvals.resolve(fresh_bus_pending[0]['id'], True, 're-approved after recovery')
    final = fresh.run_pending(limit=1)
    assert final[0]['state'] == 'completed' and final[0]['verified'] is True
    assert _effect_lines(effects) == ['s1', 's2']  # s2 نفذت مرة واحدة فقط
