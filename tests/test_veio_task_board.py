# -*- coding: utf-8 -*-
"""اختبارات لوحة المهام الحية — مرآة أحداث الناقل مع استمرارية وحدود صريحة."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

import modules.core.features.veio_task_board as task_board_module
from modules.foundation.events import EventBus, EventError
from modules.core.veio_task_board import (MAX_DECISIONS, MAX_TASKS,
                                          TaskBoard, TaskBoardError, bucket_of)
from modules.ui.taskboard_bridge import format_snapshot
from modules.ui.i18n import translate_text


def _board(store=None):
    return TaskBoard(EventBus(), store_path=store)


# --- أساس -------------------------------------------------------------------------------

def test_board_requires_bus():
    with pytest.raises(TaskBoardError):
        TaskBoard(None)


def test_bucket_of_maps_known_and_unknown_states():
    assert bucket_of('RUNNING') == 'running'
    assert bucket_of('WAITING_FOR_APPROVAL') == 'waiting_for_user'
    assert bucket_of('COMPLETED') == 'completed'
    assert bucket_of('something_new') == 'other'


# --- مهام Durable ------------------------------------------------------------------------

def test_board_mirrors_durable_state_and_history():
    bus = EventBus()
    board = TaskBoard(bus)
    bus.publish('durable.task_updated', {'task_id': 'durable-a', 'state': 'pending'})
    bus.publish('durable.task_updated', {'task_id': 'durable-a', 'state': 'running'})
    snap = board.snapshot()
    assert snap['counts'] == {'running': 1}
    # المهمة وصلت running عبر pending — اللقطة تعرض الحالة الأخيرة وآخر تحديث
    bus.publish('durable.task_updated', {'task_id': 'durable-a', 'state': 'completed'})
    row = board.snapshot()['tasks'][0]
    assert row['state'] == 'completed'
    assert [h['state'] for h in row['history']] == ['pending', 'running', 'completed']
    assert board.snapshot()['counts'] == {'completed': 1}


def test_board_tracks_task_runner_events():
    bus = EventBus()
    board = TaskBoard(bus)
    bus.publish('task.created', {'task_id': 't-1'})
    assert board.snapshot()['tasks'][0]['state'] == 'CREATED'
    bus.publish('task.progress', {'task_id': 't-1', 'progress': 0.5})
    row = board.snapshot()['tasks'][0]
    assert row['progress'] == 0.5
    bus.publish('task.failed', {'task_id': 't-1', 'error': 'boom'})
    row = board.snapshot()['tasks'][0]
    assert row['state'] == 'FAILED' and row['error'] == 'boom'


def test_task_runner_cancelled_and_needs_approval():
    bus = EventBus()
    board = TaskBoard(bus)
    bus.publish('task.needs_approval', {'task_id': 't-2', 'action': 'send email'})
    assert board.snapshot()['counts'] == {'waiting_for_user': 1}
    bus.publish('task.cancelled', {'task_id': 't-2'})
    assert board.snapshot()['counts'] == {'cancelled': 1}


def test_progress_of_unknown_task_is_ignored_not_invented():
    bus = EventBus()
    board = TaskBoard(bus)
    bus.publish('task.progress', {'task_id': 'ghost', 'progress': 0.9})
    assert board.snapshot()['tasks'] == []


# --- الموافقات والقرارات والBrief ------------------------------------------------------------

def test_approval_flow_pending_then_resolved():
    bus = EventBus()
    board = TaskBoard(bus)
    bus.publish('approval.requested', {'request_id': 'r-1', 'action': 'gmail.send x'})
    pending = board.snapshot()['pending_approvals']
    assert len(pending) == 1 and pending[0]['status'] == 'pending'
    bus.publish('approval.resolved', {'request_id': 'r-1', 'decision': 'approved'})
    assert board.snapshot()['pending_approvals'] == []


def test_proactive_decisions_feed_newest_first():
    bus = EventBus()
    board = TaskBoard(bus)
    for i in range(3):
        bus.publish('proactive.decision', {'event_key': f'k{i}', 'decision': 'digest'})
    feed = board.snapshot()['decisions']
    assert [row['event_key'] for row in feed] == ['k2', 'k1', 'k0']


def test_last_brief_recorded():
    bus = EventBus()
    board = TaskBoard(bus)
    bus.publish('proactive.brief_ready', {'brief_id': 'brief-20261212'})
    assert board.snapshot()['last_brief']['brief_id'] == 'brief-20261212'


# --- الحدود -------------------------------------------------------------------------------

def test_task_cap_evicts_terminal_first():
    bus = EventBus()
    board = TaskBoard(bus)
    for i in range(MAX_TASKS):
        bus.publish('durable.task_updated', {'task_id': f'old-{i}', 'state': 'completed'})
    assert len(board.snapshot()['tasks']) == MAX_TASKS
    bus.publish('durable.task_updated', {'task_id': 'fresh', 'state': 'running'})
    snap = board.snapshot()
    assert len(snap['tasks']) == MAX_TASKS
    ids = {row['task_id'] for row in snap['tasks']}
    assert 'fresh' in ids and 'old-0' not in ids


def test_decisions_feed_capped():
    bus = EventBus()
    board = TaskBoard(bus)
    for i in range(MAX_DECISIONS + 20):
        bus.publish('proactive.decision', {'event_key': f'k{i}', 'decision': 'notify'})
    feed = board.snapshot()['decisions']
    assert len(feed) == MAX_DECISIONS
    assert feed[0]['event_key'] == f'k{MAX_DECISIONS + 19}'


# --- الاستمرارية ----------------------------------------------------------------------------

def test_persistence_roundtrip(tmp_path):
    store = tmp_path / 'board.json'
    bus = EventBus()
    board = TaskBoard(bus, store_path=store)
    bus.publish('durable.task_updated', {'task_id': 'durable-p', 'state': 'running'})
    bus.publish('approval.requested', {'request_id': 'r-9', 'action': 'delete file'})
    bus.publish('proactive.decision', {'event_key': 'k', 'decision': 'notify'})
    bus.publish('proactive.brief_ready', {'brief_id': 'b-9'})
    assert store.exists()
    restored = TaskBoard(EventBus(), store_path=store)
    snap = restored.snapshot()
    assert snap['tasks'][0]['task_id'] == 'durable-p'
    assert snap['tasks'][0]['state'] == 'running'
    assert snap['pending_approvals'][0]['request_id'] == 'r-9'
    assert snap['decisions'][0]['decision'] == 'notify'
    assert snap['last_brief']['brief_id'] == 'b-9'


def test_corrupt_store_starts_empty(tmp_path):
    store = tmp_path / 'board.json'
    store.write_text('not json{', encoding='utf-8')
    board = _board(store)
    assert board.snapshot()['tasks'] == []


def test_store_survives_unserializable_rows(tmp_path):
    store = tmp_path / 'board.json'
    bus = EventBus()
    board = TaskBoard(bus, store_path=store)
    bus.publish('task.created', {'task_id': 'x-1'})
    data = json.loads(store.read_text(encoding='utf-8'))
    assert isinstance(data['tasks'], list)


# --- عزل الناقل ----------------------------------------------------------------------------

def test_invalid_event_payload_rejected_by_bus_not_board():
    bus = EventBus()
    board = TaskBoard(bus)
    with pytest.raises(EventError):
        bus.publish('durable.task_updated', {'task_id': 'x'})  # حالة ناقصة
    assert board.snapshot()['tasks'] == []


def test_close_stops_mirroring():
    bus = EventBus()
    board = TaskBoard(bus)
    bus.publish('durable.task_updated', {'task_id': 'a', 'state': 'running'})
    board.close()
    bus.publish('durable.task_updated', {'task_id': 'b', 'state': 'running'})
    snap = board.snapshot()
    assert {row['task_id'] for row in snap['tasks']} == {'a'}


def test_task_board_refuses_reparse_store_path(tmp_path, monkeypatch):
    store = tmp_path / "board.json"
    original = task_board_module.has_reparse_component
    monkeypatch.setattr(
        task_board_module, "has_reparse_component",
        lambda candidate: Path(candidate) == store or original(candidate),
    )
    with pytest.raises(TaskBoardError, match="redirected"):
        TaskBoard(EventBus(), store_path=store)


def test_task_board_refuses_oversized_snapshot_during_read(tmp_path, monkeypatch):
    import io

    store = tmp_path / "board.json"
    store.write_text("{}", encoding="utf-8")
    original = Path.open

    def oversized_open(path, mode="r", *args, **kwargs):
        if Path(path) == store and mode == "rb":
            return io.BytesIO(b" " * (task_board_module.MAX_TASK_BOARD_FILE_BYTES + 1))
        return original(path, mode, *args, **kwargs)

    monkeypatch.setattr(Path, "open", oversized_open)
    with pytest.raises(TaskBoardError, match="2 MiB"):
        TaskBoard(EventBus(), store_path=store)


def test_task_board_save_is_atomic_and_leaves_no_temporary_files(tmp_path):
    store = tmp_path / "nested" / "board.json"
    bus = EventBus()
    board = TaskBoard(bus, store_path=store)
    bus.publish("durable.task_updated", {"task_id": "safe", "state": "running"})
    assert json.loads(store.read_text(encoding="utf-8"))["tasks"][0]["task_id"] == "safe"
    assert list(store.parent.glob(".board.json.*.tmp")) == []


def test_snapshot_returns_defensive_copies_of_nested_state():
    bus = EventBus()
    board = TaskBoard(bus)
    bus.publish("durable.task_updated", {"task_id": "copy-safe", "state": "running"})
    bus.publish("approval.requested", {"request_id": "copy-approval", "action": "original action"})
    bus.publish("proactive.decision", {"event_key": "copy-decision", "decision": "notify"})
    bus.publish("proactive.brief_ready", {"brief_id": "original-brief"})

    snapshot = board.snapshot()
    snapshot["tasks"][0]["history"][0]["state"] = "tampered"
    snapshot["pending_approvals"][0]["action"] = "tampered"
    snapshot["decisions"][0]["decision"] = "tampered"
    snapshot["last_brief"]["brief_id"] = "tampered"

    fresh = board.snapshot()
    assert fresh["tasks"][0]["history"][0]["state"] == "running"
    assert fresh["pending_approvals"][0]["action"] == "original action"
    assert fresh["decisions"][0]["decision"] == "notify"
    assert fresh["last_brief"]["brief_id"] == "original-brief"

def test_persistence_merges_updates_from_two_stale_task_board_instances(tmp_path):
    store = tmp_path / "shared-board.json"
    bus_a, bus_b = EventBus(), EventBus()
    board_a = TaskBoard(bus_a, store_path=store)
    board_b = TaskBoard(bus_b, store_path=store)

    # Both instances loaded the same empty snapshot before either update.
    bus_a.publish('durable.task_updated', {'task_id': 'task-a', 'state': 'running'})
    bus_b.publish('durable.task_updated', {'task_id': 'task-b', 'state': 'pending'})

    saved = json.loads(store.read_text(encoding='utf-8'))
    assert {row['task_id'] for row in saved['tasks']} == {'task-a', 'task-b'}
    assert {row['task_id'] for row in board_b.snapshot()['tasks']} == {'task-a', 'task-b'}


def test_stale_task_board_does_not_resurrect_resolved_approval(tmp_path):
    store = tmp_path / "shared-approvals.json"
    bus_a, bus_b = EventBus(), EventBus()
    board_a = TaskBoard(bus_a, store_path=store)
    board_b = TaskBoard(bus_b, store_path=store)

    bus_a.publish('approval.requested', {
        'request_id': 'approval-one', 'action': 'approve safe action'
    })
    assert board_b.snapshot()['pending_approvals'] == []

    bus_b.publish('approval.resolved', {
        'request_id': 'approval-one', 'decision': 'approved'
    })
    # An unrelated update and a delayed duplicate request from the stale
    # instance must not rewrite its old pending approval over the tombstone.
    bus_a.publish('durable.task_updated', {
        'task_id': 'after-resolution', 'state': 'running'
    })
    bus_a.publish('approval.requested', {
        'request_id': 'approval-one', 'action': 'stale replay'
    })

    restored = TaskBoard(EventBus(), store_path=store)
    assert restored.snapshot()['pending_approvals'] == []
    saved = json.loads(store.read_text(encoding='utf-8'))
    assert 'approval-one' in saved['resolved_approvals']


def test_task_board_persistence_failure_is_visible_to_event_bus(tmp_path, monkeypatch):
    store = tmp_path / 'board.json'
    bus = EventBus()
    board = TaskBoard(bus, store_path=store)
    original = task_board_module.has_reparse_component

    def redirected_after_init(candidate):
        if Path(candidate) == store:
            return True
        return original(candidate)

    monkeypatch.setattr(task_board_module, 'has_reparse_component', redirected_after_init)
    event = bus.publish('durable.task_updated', {'task_id': 'unsafe', 'state': 'running'})

    assert event.payload['task_id'] == 'unsafe'
    assert board.snapshot()['persistence_error'] == (
        'task board storage path contains a redirected component'
    )
    assert bus.subscriber_errors
    assert not store.exists()

def test_failed_task_board_delta_is_retried_with_the_next_successful_save(tmp_path, monkeypatch):
    store = tmp_path / 'retry-board.json'
    bus = EventBus()
    board = TaskBoard(bus, store_path=store)
    original = task_board_module.has_reparse_component

    monkeypatch.setattr(
        task_board_module, 'has_reparse_component',
        lambda candidate: Path(candidate) == store or original(candidate),
    )
    bus.publish('durable.task_updated', {'task_id': 'queued-delta', 'state': 'running'})
    assert board.snapshot()['persistence_error']

    monkeypatch.setattr(task_board_module, 'has_reparse_component', original)
    bus.publish('durable.task_updated', {'task_id': 'new-delta', 'state': 'pending'})

    saved = json.loads(store.read_text(encoding='utf-8'))
    assert {row['task_id'] for row in saved['tasks']} == {'queued-delta', 'new-delta'}
    assert board.snapshot()['persistence_error'] == ''



def test_orchestrated_task_waits_for_final_verification_before_board_completion():
    bus = EventBus()
    board = TaskBoard(bus)

    bus.publish('task.created', {
        'task_id': 'agent-task-a',
        'journal_id': 44,
        'goal': 'مهمة وكيل مستقلة',
        'priority': 4,
        'steps': 1,
    })
    bus.publish('durable.task_updated', {
        'task_id': 'agent-task-a',
        'state': 'completed',
    })

    row = board.snapshot()['tasks'][0]
    assert row['state'] == 'VERIFYING'
    assert board.snapshot()['counts'] == {'running': 1}

    bus.publish('task.verification', {
        'task_id': 'agent-task-a',
        'passed': True,
        'reason': 'final output verifier passed',
    })
    assert board.snapshot()['tasks'][0]['state'] == 'VERIFYING'

    bus.publish('task.completed', {
        'task_id': 'agent-task-a',
        'verified': True,
    })
    row = board.snapshot()['tasks'][0]
    assert row['state'] == 'COMPLETED'
    assert board.snapshot()['counts'] == {'completed': 1}


def test_board_exposes_external_reconciliation_as_waiting_for_user():
    bus = EventBus()
    board = TaskBoard(bus)
    bus.publish('task.created', {
        'task_id': 'agent-reconcile-a',
        'journal_id': 55,
        'goal': 'إلغاء آمن',
        'priority': 4,
        'steps': 1,
    })

    bus.publish('task.needs_reconciliation', {
        'task_id': 'agent-reconcile-a',
        'step_id': 'agent-reconcile-a-step-1',
        'key': 'effect-key-a',
    })

    row = board.snapshot()['tasks'][0]
    assert row['state'] == 'needs_reconciliation'
    assert board.snapshot()['counts'] == {'waiting_for_user': 1}
    assert row['events'][-1]['kind'] == 'needs_reconciliation'
    assert row['events'][-1]['step_id'] == 'agent-reconcile-a-step-1'

    bus.publish('task.cancelled', {
        'task_id': 'agent-reconcile-a',
        'reason': 'cancelled by user',
    })
    assert board.snapshot()['tasks'][0]['state'] == 'CANCELLED'
    rendered = format_snapshot(board.snapshot())
    assert 'مهام تحتاج مصالحة' in rendered
    assert 'ملغاة — أثر خارجي غير محسوم' in rendered


def test_taskboard_sidebar_lists_reconciliation_tasks_safely():
    rendered = format_snapshot({
        'tasks': [{
            'task_id': 'agent-1',
            'goal': '<مهمة> تحتاج مصالحة',
            'state': 'needs_reconciliation',
        }],
        'counts': {'waiting_for_user': 1},
        'pending_approvals': [],
        'decisions': [],
        'sources': [],
    })

    assert 'مهام تحتاج مصالحة' in rendered
    assert '&lt;مهمة&gt; تحتاج مصالحة' in rendered
    assert '<مهمة>' not in rendered


def test_taskboard_reconciliation_labels_have_english_translations():
    assert translate_text("مهام تحتاج مصالحة", "en") == "Tasks requiring reconciliation"
    assert translate_text("ملغاة — أثر خارجي غير محسوم", "en") == (
        "Cancelled — external effect unresolved"
    )
    assert translate_text("بانتظار المصالحة", "en") == "Awaiting reconciliation"
