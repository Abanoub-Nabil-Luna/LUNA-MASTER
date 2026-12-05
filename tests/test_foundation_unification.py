# -*- coding: utf-8 -*-
"""توحيد D-07 — خطوة 1: عقد حالة المهام مصدره المكتبة النقية modules/foundation/tasks.py.

يثبت ثلاثة أمور:
1. العقد الكانوني (ORCHESTRATOR_*_TRANSITIONS) سليم ومتسق مع مفردات Task/TaskRunner.
2. تكافؤ سلوكي: TaskOrchestrator يعمل نفس السلوك السابق بعد أن صار يفرض
   الانتقالات عبر legal_orchestrator_transition (لا تغيير سلوك — فرض وتوثيق).
3. إثبات ربط: الواجهة الحية (main.py → loky_foundation) تفوض العقد للمكتبة
   النقية modules.foundation.tasks — المكتبة لم تعد غير مربوطة بالتشغيل.
"""
import sys
import uuid
from pathlib import Path

import pytest

from modules.foundation.tasks import (
    CANCELLED, COMPLETED, FAILED, READY, RUNNING, TASK_STATES,
    WAITING_FOR_APPROVAL, ORCHESTRATOR_STATES, ORCHESTRATOR_STATE_ALIASES,
    ORCHESTRATOR_TASK_TRANSITIONS, ORCHESTRATOR_TERMINAL_STATES,
    ORCHESTRATOR_STEP_TRANSITIONS, legal_orchestrator_transition,
)
from modules.core.loky_foundation import (
    AutonomyPolicy, EventBus, SecurityPolicy, TaskOrchestrator,
)


# ── 1) سلامة العقد الكانوني ─────────────────────────────────────────────────

def test_contract_states_and_terminals():
    assert ORCHESTRATOR_STATES == ('pending', 'waiting_approval', 'running',
                                   'completed', 'failed', 'cancelled')
    assert ORCHESTRATOR_TERMINAL_STATES == ('completed', 'failed', 'cancelled')
    # مستوى الخطوة يغطي الحالات الست كلها؛ مستوى المهمة لا يعرف
    # waiting_approval إطلاقًا (حالة خطوة فقط — موثق في العقد).
    assert set(ORCHESTRATOR_STEP_TRANSITIONS) == set(ORCHESTRATOR_STATES)
    assert set(ORCHESTRATOR_TASK_TRANSITIONS) == set(ORCHESTRATOR_STATES) - {'waiting_approval'}
    for table in (ORCHESTRATOR_STEP_TRANSITIONS, ORCHESTRATOR_TASK_TRANSITIONS):
        for targets in table.values():
            assert set(targets) <= set(ORCHESTRATOR_STATES)


def test_contract_aliases_bridge_to_canonical_vocabulary():
    # كل حالة تشغيلية تقابل حالة كانونية معروفة لدى Task/TaskRunner — لا مفردات يتيمة.
    assert set(ORCHESTRATOR_STATE_ALIASES) == set(ORCHESTRATOR_STATES)
    assert set(ORCHESTRATOR_STATE_ALIASES.values()) <= set(TASK_STATES)
    assert ORCHESTRATOR_STATE_ALIASES['pending'] == READY
    assert ORCHESTRATOR_STATE_ALIASES['waiting_approval'] == WAITING_FOR_APPROVAL
    assert ORCHESTRATOR_STATE_ALIASES['running'] == RUNNING
    assert ORCHESTRATOR_STATE_ALIASES['completed'] == COMPLETED
    assert ORCHESTRATOR_STATE_ALIASES['failed'] == FAILED
    assert ORCHESTRATOR_STATE_ALIASES['cancelled'] == CANCELLED


def test_contract_legal_and_illegal_transitions():
    # خطوة: المسار المعروف كله مسموح.
    assert legal_orchestrator_transition('pending', 'waiting_approval', scope='step')
    assert legal_orchestrator_transition('pending', 'running', scope='step')
    assert legal_orchestrator_transition('waiting_approval', 'running', scope='step')
    assert legal_orchestrator_transition('running', 'completed', scope='step')
    assert legal_orchestrator_transition('running', 'failed', scope='step')
    assert legal_orchestrator_transition('running', 'pending', scope='step')   # استرداد
    assert legal_orchestrator_transition('running', 'cancelled', scope='step')
    # خطوة: نهائيات لا تخرج منها.
    for terminal in ('completed', 'failed', 'cancelled'):
        assert not legal_orchestrator_transition(terminal, 'running', scope='step')
    # مهمة: failed ليست نهائية الانتقال (إعادة تنفيذ خطوة أخرى جائزة) لكن completed/cancelled نهائيتان.
    assert legal_orchestrator_transition('failed', 'running', scope='task')
    assert legal_orchestrator_transition('failed', 'pending', scope='task')
    assert not legal_orchestrator_transition('failed', 'completed', scope='task')
    assert not legal_orchestrator_transition('completed', 'running', scope='task')
    assert not legal_orchestrator_transition('cancelled', 'pending', scope='task')
    # نطاق غير معروف = خطأ صريح.
    with pytest.raises(ValueError):
        legal_orchestrator_transition('pending', 'running', scope='nope')


# ── 2) تكافؤ السلوك بعد الفرض ───────────────────────────────────────────────

def test_orchestrator_state_sets_derive_from_contract():
    assert TaskOrchestrator.VALID_STATES == set(ORCHESTRATOR_STATES)
    assert TaskOrchestrator.TERMINAL_STATES == set(ORCHESTRATOR_TERMINAL_STATES)
    assert TaskOrchestrator.INITIAL_STATE == 'pending'


def test_equivalence_full_low_risk_lifecycle(tmp_path):
    orch = TaskOrchestrator(tmp_path, SecurityPolicy(tmp_path), EventBus())
    ran = []
    orch.register_handler('echo', lambda params: ran.append(params['v']) or 'ok')
    task = orch.create_task('دورة كاملة', [
        {'id': 'a', 'title': 'خطوة', 'action': 'echo', 'params': {'v': 1}, 'risk': 'low'},
    ])
    assert task['status'] == 'pending'
    outcome = orch.execute_step(task['id'], 'a')
    assert outcome['status'] == 'completed'
    stored = orch._find_task(task['id'])
    assert stored['status'] == 'completed'
    assert stored['steps'][0]['status'] == 'completed'
    assert ran == [1]


def test_equivalence_high_risk_waiting_approval_then_complete(tmp_path):
    policy = SecurityPolicy(tmp_path)
    orch = TaskOrchestrator(tmp_path, policy, EventBus())
    orch.register_handler('risky', lambda params: 'done')
    task = orch.create_task('خطوة عالية الخطورة', [
        {'id': 'x', 'title': 'محذرة', 'action': 'risky', 'params': {}, 'risk': 'high'},
    ])
    waiting = orch.execute_step(task['id'], 'x')
    assert waiting['status'] == 'waiting_approval'
    token = waiting['approval_token']
    stored = orch._find_task(task['id'])
    assert stored['steps'][0]['status'] == 'waiting_approval'
    assert stored['steps'][0]['approval_token'] == token
    assert policy.approve(token, True)
    assert orch.execute_step(task['id'], 'x', token)['status'] == 'completed'


def test_equivalence_multi_step_failure_then_other_step(tmp_path):
    # فشل خطوة (المهمة failed) ثم تنفيذ خطوة أخرى مستقلة: failed → running → pending.
    orch = TaskOrchestrator(tmp_path, SecurityPolicy(tmp_path), EventBus())
    orch.register_handler('boom', lambda params: (_ for _ in ()).throw(RuntimeError('انفجرت')))
    orch.register_handler('fine', lambda params: 'تم')
    task = orch.create_task('متعددة', [
        {'id': 'a', 'title': 'تفشل', 'action': 'boom', 'params': {}, 'risk': 'low'},
        {'id': 'b', 'title': 'تنجح', 'action': 'fine', 'params': {}, 'risk': 'low'},
    ])
    assert orch.execute_step(task['id'], 'a')['status'] == 'failed'
    assert orch._find_task(task['id'])['status'] == 'failed'
    assert orch.execute_step(task['id'], 'b')['status'] == 'completed'
    stored = orch._find_task(task['id'])
    # الخطوة ب اكتملت لكن أ فشلت — المهمة تعود pending لا completed (نفس السلوك السابق).
    assert stored['status'] == 'pending'
    assert stored['steps'][0]['status'] == 'failed'
    assert stored['steps'][1]['status'] == 'completed'


def test_equivalence_cancel_and_recovery(tmp_path):
    orch = TaskOrchestrator(tmp_path, SecurityPolicy(tmp_path), EventBus())
    orch.register_handler('hold', lambda params: 'تم')
    task = orch.create_task('إلغاء واسترداد', [
        {'id': 'a', 'title': 'واحدة', 'action': 'hold', 'params': {}, 'risk': 'low'},
        {'id': 'b', 'title': 'اثنتان', 'action': 'hold', 'params': {}, 'risk': 'low'},
    ])
    assert orch.cancel_task(task['id'], 'طلب المستخدم') is True
    stored = orch._find_task(task['id'])
    assert stored['status'] == 'cancelled'
    assert all(s['status'] == 'cancelled' for s in stored['steps'])
    assert orch.cancel_task(task['id']) is False          # نهائية — لا إلغاء مرتين

    # استرداد بعد عطل: مهمة running مخزّنة تعود pending مع أثر recovered.
    task2 = orch.create_task('استرداد', [
        {'id': 'r', 'title': 'متوقفة', 'action': 'hold', 'params': {}, 'risk': 'low'},
    ])
    store_data = orch.store.read()
    for t in store_data['tasks']:
        if t['id'] == task2['id']:
            t['status'] = 'running'
            t['steps'][0]['status'] = 'running'
    orch.store.write(store_data)
    assert orch.recover_stale_tasks() >= 1
    stored2 = orch._find_task(task2['id'])
    assert stored2['status'] == 'pending'
    assert stored2['steps'][0]['status'] == 'pending'
    assert stored2['steps'][0]['recovered'] is True


def test_illegal_transition_raises_explicitly():
    # الفرض الجديد: انتقال خارج العقد = ValueError صريح، لا صمت.
    with pytest.raises(ValueError):
        TaskOrchestrator._task_transition('completed', 'running', task_id='t1')
    with pytest.raises(ValueError):
        TaskOrchestrator._step_transition('cancelled', 'running', step_id='s1')
    with pytest.raises(ValueError):
        TaskOrchestrator._step_transition('unknown_state', 'running', step_id='s2')


def test_execute_step_on_terminal_step_returns_status_without_transition(tmp_path):
    # سلوك محفوظ: خطوة منتهية لا يُعاد تنفيذها — تُعاد حالة الخطوة دون انتقال.
    orch = TaskOrchestrator(tmp_path, SecurityPolicy(tmp_path), EventBus())
    orch.register_handler('echo', lambda params: 'ok')
    task = orch.create_task('منتهية', [
        {'id': 'a', 'title': 'منجزة', 'action': 'echo', 'params': {}, 'risk': 'low'},
    ])
    orch.execute_step(task['id'], 'a')
    again = orch.execute_step(task['id'], 'a')
    assert again['status'] == 'completed'
    assert 'message' in again


# ── 3) إثبات الربط: الواجهة الحية تفوض العقد للمكتبة النقية ─────────────────

def test_live_interface_delegates_contract_to_pure_library(tmp_path):
    # main.py يستورد loky_foundation من sys.path (modules/core محقونة)، بينما
    # الاختبارات تستورد modules.core.loky_foundation — الوحدتان الغلافيتان
    # منفصلتان (ملاحظة معمارية قائمة قبل التوحيد، مسجلة لخطوة لاحقة)، لكن
    # عقد الحالة الذي يفرضه كل منهما كائن واحد من المكتبة النقية
    # modules.foundation.tasks — وهذا هو مضمون توحيد D-07.
    modules_core = Path(__file__).resolve().parents[1] / 'modules' / 'core'
    sys.path.insert(0, str(modules_core))
    try:
        for name in [n for n in list(sys.modules) if n == 'loky_foundation']:
            del sys.modules[name]
        import loky_foundation as live
    finally:
        sys.path.remove(str(modules_core))

    assert live.legal_orchestrator_transition.__module__ == 'modules.foundation.tasks'
    # العقد نفسه (نفس الكائنات من المكتبة النقية) لا نسخ مكررة منه:
    assert live.ORCHESTRATOR_STATES is ORCHESTRATOR_STATES
    assert live.ORCHESTRATOR_TASK_TRANSITIONS is ORCHESTRATOR_TASK_TRANSITIONS
    assert live.legal_orchestrator_transition is legal_orchestrator_transition
    assert live.TaskOrchestrator.VALID_STATES == set(ORCHESTRATOR_STATES)
    assert live.TaskOrchestrator.INITIAL_STATE == 'pending'


def test_contract_survives_import_via_package_path():
    # استيراد الحزمتين معًا لا يولّد نسخة ثانية من العقد (namespace واحد للمكتبة).
    import modules.foundation.tasks as lib_tasks
    import modules.core.loky_foundation as core_foundation
    assert core_foundation.ORCHESTRATOR_TASK_TRANSITIONS is lib_tasks.ORCHESTRATOR_TASK_TRANSITIONS
    assert core_foundation.legal_orchestrator_transition is lib_tasks.legal_orchestrator_transition


def test_unification_does_not_change_persisted_json_shape(tmp_path):
    # صيغة tasks.json المخزنة كما هي — لا هجرة بيانات ولا تغيير معرفات.
    orch = TaskOrchestrator(tmp_path, SecurityPolicy(tmp_path), EventBus())
    orch.register_handler('echo', lambda params: 'ok')
    task = orch.create_task('شكل التخزين', [
        {'id': 'a', 'title': 'خطوة', 'action': 'echo', 'params': {}, 'risk': 'low'},
    ], project_id='proj-1', priority=5)
    orch.execute_step(task['id'], 'a')
    stored = orch.store.read()
    assert stored['version'] == 1
    row = stored['tasks'][0]
    assert row['id'] == task['id'] and row['project_id'] == 'proj-1'
    assert set(row) >= {'id', 'title', 'project_id', 'status', 'steps', 'priority',
                        'created_at', 'updated_at'}
    assert row['status'] == 'completed'
