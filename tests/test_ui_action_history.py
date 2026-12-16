"""Tests for command history, undo/redo and action timeline widgets."""
from __future__ import annotations

import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtWidgets import QApplication

from modules.ui.action_history import (
    ActionHistoryStore, ActionHistoryWidget, ActionOutcome, CommandError,
    CommandStack, UndoCommand, UndoRedoBar,
)


@pytest.fixture(scope="module")
def app():
    instance = QApplication.instance() or QApplication([])
    yield instance


def command(key, label, state, value):
    return UndoCommand(
        key, label,
        execute=lambda: state.__setitem__("value", value),
        undo_callback=lambda: state.__setitem__("value", None),
        redo_callback=lambda: state.__setitem__("value", value),
    )


def test_command_stack_push_undo_and_redo_updates_state():
    stack = CommandStack()
    state = {"value": None}
    events = []
    stack.command_executed.connect(events.append)
    assert stack.push(command("set", "Set value", state, 10))
    assert state["value"] == 10
    assert stack.can_undo and not stack.can_redo
    assert stack.undo()
    assert state["value"] is None
    assert stack.can_redo
    assert stack.redo()
    assert state["value"] == 10
    assert events == ["set"]


def test_command_stack_failed_execute_does_not_enter_history():
    stack = CommandStack()
    failures = []
    stack.command_failed.connect(lambda *args: failures.append(args))
    bad = UndoCommand("bad", "Bad", lambda: (_ for _ in ()).throw(RuntimeError("fail")), lambda: None)
    assert stack.push(bad) is False
    assert stack.snapshot()["undo_depth"] == 0
    assert failures[0][0] == "bad"


def test_command_stack_undo_failure_restores_command_to_undo_stack():
    stack = CommandStack()
    stack.push(UndoCommand("bad-undo", "Bad undo", lambda: None, lambda: (_ for _ in ()).throw(RuntimeError("undo"))))
    assert stack.undo() is False
    assert stack.snapshot()["undo_depth"] == 1
    assert not stack.can_redo


def test_command_stack_groups_multiple_commands_as_one_undo_step():
    stack = CommandStack()
    state = {"value": 0}
    stack.begin_group("Create workspace")
    stack.push(UndoCommand(
        "one", "Set one",
        lambda: state.__setitem__("value", state["value"] + 1),
        lambda: state.__setitem__("value", state["value"] - 1),
    ))
    stack.push(UndoCommand(
        "two", "Set two",
        lambda: state.__setitem__("value", state["value"] + 2),
        lambda: state.__setitem__("value", state["value"] - 2),
    ))
    assert state["value"] == 3
    assert stack.end_group()
    assert stack.snapshot()["undo_depth"] == 1
    assert stack.undo()
    assert state["value"] == 0
    assert stack.redo()
    assert state["value"] == 3


def test_command_stack_nested_groups_and_abort_roll_back():
    stack = CommandStack()
    state = {"value": 0}
    stack.begin_group("outer")
    stack.push(UndoCommand("a", "A", lambda: state.__setitem__("value", 1), lambda: state.__setitem__("value", 0)))
    stack.begin_group("inner")
    stack.push(UndoCommand("b", "B", lambda: state.__setitem__("value", 2), lambda: state.__setitem__("value", 1)))
    stack.end_group()
    stack.end_group()
    assert stack.snapshot()["undo_depth"] == 1
    assert stack.undo()
    assert state["value"] == 0
    stack.begin_group("abort")
    stack.push(UndoCommand("c", "C", lambda: state.__setitem__("value", 5), lambda: state.__setitem__("value", 0)))
    assert stack.abort_group()
    assert state["value"] == 0


def test_command_stack_limits_depth_and_rejects_clear_during_group():
    stack = CommandStack(max_depth=2)
    state = {"value": 0}
    for index in range(3):
        stack.push(command(str(index), str(index), state, index))
    assert stack.snapshot()["undo_depth"] == 2
    stack.begin_group("active")
    with pytest.raises(CommandError):
        stack.clear()
    stack.abort_group()
    stack.clear()
    assert stack.snapshot()["undo_depth"] == 0


def test_command_stack_prevents_reentrant_execution():
    stack = CommandStack()
    inner = command("inner", "Inner", {"value": None}, 1)
    outer = UndoCommand("outer", "Outer", lambda: stack.push(inner), lambda: None)
    assert stack.push(outer) is False
    assert stack.snapshot()["undo_depth"] == 0


def test_undo_redo_bar_tracks_stack_availability():
    stack = CommandStack()
    bar = UndoRedoBar(stack)
    assert not bar.undo_button.isEnabled()
    stack.push(command("one", "One", {"value": None}, 1))
    assert bar.undo_button.isEnabled()
    bar.undo_button.click()
    assert bar.redo_button.isEnabled()


def test_action_history_store_redacts_sensitive_metadata_recursively():
    store = ActionHistoryStore()
    record = store.add(
        "files.export", "Export files",
        metadata={"api_key": "secret", "nested": {"password": "pw", "format": "zip"}},
    )
    assert record.metadata["api_key"] == "[REDACTED]"
    assert record.metadata["nested"]["password"] == "[REDACTED]"
    assert "secret" not in repr(store.snapshot())


def test_action_history_store_updates_outcome_duration_and_errors():
    store = ActionHistoryStore()
    record = store.add("sync.run", "Sync", source="background")
    finished = store.update(
        record.record_id, ActionOutcome.FAILED,
        duration_ms=1250, error_type="NetworkError", error_message="offline",
    )
    assert finished.outcome is ActionOutcome.FAILED
    assert finished.duration_ms == 1250
    assert finished.error_type == "NetworkError"
    assert finished.finished_at


def test_action_history_store_filters_and_bounds_records():
    store = ActionHistoryStore(max_records=10)
    for index in range(12):
        record = store.add(f"task.{index}", f"Task {index}")
        if index % 2:
            store.update(record.record_id, ActionOutcome.SUCCEEDED)
    assert len(store.list()) == 10
    assert len(store.list(outcome=ActionOutcome.SUCCEEDED)) == 5
    assert len(store.list(query="Task 11")) == 1


def test_action_history_store_clear_notifies_subscribers():
    store = ActionHistoryStore()
    events = []
    store.subscribe(events.append)
    store.add("task.run", "Run")
    assert store.clear() == 1
    assert events[-1] is None


def test_action_history_widget_filters_searches_and_tracks_updates(app):
    store = ActionHistoryStore()
    success = store.add("files.export", "Export", source="files")
    store.update(success.record_id, ActionOutcome.SUCCEEDED)
    store.add("sync.run", "Sync", source="network", outcome=ActionOutcome.FAILED)
    widget = ActionHistoryWidget(store)
    assert widget.rows_layout.count() == 3
    widget.filters.set_selected(("failed",))
    assert widget.rows_layout.count() == 2
    widget.search.setText("Sync")
    widget.search.flush()
    assert widget.rows_layout.count() == 2
    store.clear()
    assert widget.rows_layout.count() == 1
