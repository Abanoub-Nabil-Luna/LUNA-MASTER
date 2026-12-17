# -*- coding: utf-8 -*-
"""اختبارات ربط كل مهمة بسجل أذوناتها وأحداثها على لوحة المهام الحية."""
from __future__ import annotations

from modules.core.features.veio_task_board import TaskBoard
from modules.foundation.events import EventBus


def _board_with_created_row(tmp_path):
    bus = EventBus()
    board = TaskBoard(bus, store_path=tmp_path / 'board.json')
    bus.publish('task.created', {
        'task_id': 'durable-abc', 'goal': 'هدف الاختبار',
        'priority': 2, 'journal_id': 7}, source='task_orchestrator')
    return bus, board


def test_permission_links_attach_to_known_tasks_only(tmp_path):
    bus, board = _board_with_created_row(tmp_path)
    # مهمة غير معروفة: لا صف مُختلق (مبدأ الصدق).
    bus.publish('task.permission', {
        'task_id': 'ghost', 'request_id': 'appr-1', 'step_id': 's1',
        'decision': 'requested'}, source='task_orchestrator')
    assert all(t['task_id'] != 'ghost' for t in board.snapshot()['tasks'])
    # مهمة معروفة: الرابط يُسجل بالترتيب.
    bus.publish('task.permission', {
        'task_id': 'durable-abc', 'request_id': 'appr-1', 'step_id': 's1',
        'decision': 'requested'}, source='task_orchestrator')
    bus.publish('task.permission', {
        'task_id': 'durable-abc', 'request_id': 'appr-1', 'step_id': 's1',
        'decision': 'consumed'}, source='task_orchestrator')
    row = next(t for t in board.snapshot()['tasks'] if t['task_id'] == 'durable-abc')
    assert [p['decision'] for p in row['permissions']] == ['requested', 'consumed']
    assert row['journal_id'] == 7


def test_verification_and_recovery_links_recorded(tmp_path):
    bus, board = _board_with_created_row(tmp_path)
    bus.publish('task.verification', {
        'task_id': 'durable-abc', 'passed': True, 'reason': 'all steps verified'},
        source='task_orchestrator')
    bus.publish('task.recovered', {
        'task_id': 'durable-abc', 'state': 'pending', 'dead_letter': False},
        source='task_orchestrator')
    row = next(t for t in board.snapshot()['tasks'] if t['task_id'] == 'durable-abc')
    kinds = [ev['kind'] for ev in row['events']]
    assert kinds == ['verification', 'recovered']
    assert row['events'][0]['passed'] is True
    assert row['events'][1]['state'] == 'pending'


def test_links_are_bounded(tmp_path):
    bus, board = _board_with_created_row(tmp_path)
    for index in range(40):
        bus.publish('task.permission', {
            'task_id': 'durable-abc', 'request_id': f'appr-{index}',
            'step_id': 's1', 'decision': 'requested'}, source='task_orchestrator')
    row = next(t for t in board.snapshot()['tasks'] if t['task_id'] == 'durable-abc')
    assert len(row['permissions']) == 20  # MAX_TASK_PERMISSION_LINKS
    assert row['permissions'][-1]['request_id'] == 'appr-39'


def test_subagent_state_events_mirror_as_task_rows(tmp_path):
    """حالة الوكلاء الفرعيين من مسار الفرق الحقيقي تظهر صفوفًا على اللوحة."""
    bus = EventBus()
    board = TaskBoard(bus, store_path=None)
    bus.publish('subagent.state', {
        'task_id': 'sub-1', 'state': 'running'}, source='agent_team_board')
    bus.publish('subagent.state', {
        'task_id': 'sub-2', 'state': 'failed', 'error': 'TimeoutError'},
        source='agent_team_board')
    bus.publish('subagent.state', {
        'task_id': 'sub-1', 'state': 'completed'}, source='agent_team_board')
    snapshot = board.snapshot()
    rows = {t['task_id']: t for t in snapshot['tasks']}
    assert rows['sub-1']['state'] == 'completed'
    assert rows['sub-1']['history'][-1]['state'] == 'completed'
    assert rows['sub-2']['state'] == 'failed'
    assert rows['sub-2']['error'] == 'TimeoutError'
    assert snapshot['counts']['completed'] == 1
    assert snapshot['counts']['failed'] == 1


def test_links_survive_persistence_roundtrip(tmp_path):
    bus, board = _board_with_created_row(tmp_path)
    bus.publish('task.permission', {
        'task_id': 'durable-abc', 'request_id': 'appr-1', 'step_id': 's1',
        'decision': 'requested'}, source='task_orchestrator')
    bus.publish('task.verification', {
        'task_id': 'durable-abc', 'passed': False, 'reason': 'missing file'},
        source='task_orchestrator')
    board.close()
    reopened = TaskBoard(bus, store_path=tmp_path / 'board.json')
    row = next(t for t in reopened.snapshot()['tasks'] if t['task_id'] == 'durable-abc')
    assert row['journal_id'] == 7
    assert row['permissions'][0]['request_id'] == 'appr-1'
    assert row['events'][0]['passed'] is False
    reopened.close()


def test_links_survive_corrupt_history_and_old_stores(tmp_path):
    """مخزن قديم بلا حقول الروابط يُحمَّل بحقول فارغة بلا انفجار."""
    import json
    store = tmp_path / 'board.json'
    legacy = {'tasks': [{'task_id': 'old-1', 'goal': '', 'state': 'completed',
                         'error': '', 'progress': 0.5,
                         'created_at': '2026-01-01T00:00:00+00:00',
                         'updated_at': '2026-01-01T00:00:00+00:00',
                         'history': []}],
              'approvals': [], 'decisions': [], 'last_brief': {},
              'resolved_approvals': {}}
    store.write_text(json.dumps(legacy), encoding='utf-8')
    bus = EventBus()
    board = TaskBoard(bus, store_path=store)
    row = next(t for t in board.snapshot()['tasks'] if t['task_id'] == 'old-1')
    assert row['permissions'] == [] and row['events'] == []
    assert row['journal_id'] == 0
    assert row['progress'] == 0.5
