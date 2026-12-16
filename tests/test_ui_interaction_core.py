"""Regression tests for shared VEIO action and task interaction primitives."""
from __future__ import annotations

import pytest

from modules.ui.interaction_core import (
    ActionDispatcher,
    ActionExecution,
    ActionPhase,
    ActionRegistry,
    ActionSpec,
    CancellationToken,
    DuplicateActionError,
    GenerationGate,
    InvalidTransitionError,
    OperationLedger,
    TaskCancelled,
    TaskProgress,
    UnknownActionError,
)


def _spec(action_id="test.open", callback=None, **kwargs):
    return ActionSpec(
        action_id=action_id,
        title=kwargs.pop("title", "Open"),
        callback=callback or (lambda: "opened"),
        **kwargs,
    )


def test_action_spec_normalizes_and_validates_identity():
    item = _spec("  projects.open  ", keywords=(" projects ", "", "open"))
    assert item.action_id == "projects.open"
    assert item.keywords == ("projects", "open")
    with pytest.raises(ValueError):
        _spec(" ")
    with pytest.raises(ValueError):
        _spec("x", title=" ")
    with pytest.raises(TypeError):
        ActionSpec("x", "X", None)


def test_destructive_action_gets_a_confirmation_prompt_by_default():
    item = _spec(destructive=True)
    assert item.confirmation
    assert item.destructive


def test_action_registry_register_find_update_and_remove():
    registry = ActionRegistry()
    registry.register(_spec("projects.create", title="Create project", category="Projects"))
    registry.register(_spec("chat.new", title="New chat", category="Chat"))
    assert [x.action_id for x in registry.find("project")] == ["projects.create"]
    assert registry.get("chat.new").title == "New chat"
    assert registry.update("chat.new", enabled=False).enabled is False
    assert registry.unregister("chat.new") is True
    assert registry.unregister("chat.new") is False
    with pytest.raises(UnknownActionError):
        registry.get("missing")


def test_action_registry_rejects_duplicates_without_partial_batch_write():
    registry = ActionRegistry()
    registry.register(_spec("existing"))
    with pytest.raises(DuplicateActionError):
        registry.register_many((_spec("new"), _spec("existing")))
    assert registry.find()[0].action_id == "existing"
    with pytest.raises(DuplicateActionError):
        registry.register_many((_spec("same"), _spec("same")))


def test_action_registry_batch_registration_is_one_revision():
    registry = ActionRegistry()
    initial = registry.revision
    registry.register_many((_spec("a"), _spec("b")))
    assert registry.revision == initial + 1
    assert registry.snapshot()["count"] == 2


def test_action_registry_observer_failures_do_not_break_other_observers():
    registry = ActionRegistry()
    events = []
    registry.subscribe(lambda _event: (_ for _ in ()).throw(RuntimeError("observer")))
    registry.subscribe(events.append)
    event = registry.publish
    from modules.ui.interaction_core import ActionEvent
    from datetime import datetime, timezone
    from uuid import uuid4
    item = ActionEvent("a", ActionPhase.RUNNING, uuid4().hex, datetime.now(timezone.utc).isoformat())
    event(item)
    assert events == [item]


def test_action_execution_enforces_lifecycle_and_reports_duration():
    run = ActionExecution("chat.send")
    with pytest.raises(InvalidTransitionError):
        run.transition(ActionPhase.SUCCEEDED)
    run.transition(ActionPhase.QUEUED)
    run.transition(ActionPhase.RUNNING)
    outcome = run.complete({"message_id": "m1"})
    assert outcome.succeeded
    assert outcome.phase is ActionPhase.SUCCEEDED
    assert outcome.value == {"message_id": "m1"}
    assert outcome.duration_ms >= 0
    with pytest.raises(InvalidTransitionError):
        run.transition(ActionPhase.RUNNING)


def test_action_execution_captures_failure_without_losing_action_identity():
    run = ActionExecution("file.export")
    run.transition(ActionPhase.RUNNING)
    outcome = run.fail(ValueError("invalid format"))
    assert outcome.phase is ActionPhase.FAILED
    assert outcome.error_type == "ValueError"
    assert outcome.error_message == "invalid format"
    assert outcome.action_id == "file.export"


def test_generation_gate_rejects_stale_async_results():
    gate = GenerationGate()
    first = gate.next()
    second = gate.next()
    assert second > first
    assert gate.is_current(second)
    assert not gate.is_current(first)
    gate.invalidate()
    assert not gate.is_current(second)


def test_cancellation_token_is_idempotent_and_cooperative():
    token = CancellationToken()
    assert token.cancel("user stopped") is True
    assert token.cancel("again") is False
    assert token.cancelled
    assert token.reason == "user stopped"
    with pytest.raises(TaskCancelled):
        token.raise_if_cancelled()


def test_operation_ledger_bounds_history_without_evicting_active_tasks():
    ledger = OperationLedger(max_items=2)
    ledger.add(TaskProgress("active", "Active", phase=ActionPhase.RUNNING))
    ledger.add(TaskProgress("done-1", "Done 1", phase=ActionPhase.SUCCEEDED))
    ledger.add(TaskProgress("done-2", "Done 2", phase=ActionPhase.SUCCEEDED))
    assert [x.task_id for x in ledger.list()] == ["active", "done-2"]


def test_operation_ledger_updates_progress_and_returns_snapshots():
    ledger = OperationLedger()
    ledger.add(TaskProgress("download", "Download"))
    item = ledger.update("download", phase=ActionPhase.RUNNING, current=25, total=100, message="25%")
    assert item.percent == 25
    item.message = "mutated outside"
    assert ledger.get("download").message == "25%"
    assert ledger.update("download", phase=ActionPhase.SUCCEEDED).phase is ActionPhase.SUCCEEDED
    assert ledger.clear_terminal() == 1
    assert ledger.list() == []


def test_action_dispatcher_checks_enabled_permissions_and_confirmation():
    registry = ActionRegistry()
    called = []
    registry.register(_spec("allowed", callback=lambda: called.append("allowed") or 42))
    registry.register(_spec("denied", callback=lambda: called.append("denied"), permission="admin"))
    registry.register(_spec("danger", callback=lambda: called.append("danger"), destructive=True))
    dispatcher = ActionDispatcher(
        registry,
        permission_check=lambda spec: spec.action_id != "denied",
        confirmation=lambda spec: spec.action_id != "danger",
    )
    finished, blocked = [], []
    dispatcher.action_finished.connect(lambda key, value: finished.append((key, value)))
    dispatcher.action_blocked.connect(lambda key, reason: blocked.append((key, reason)))
    dispatcher.dispatch("allowed")
    dispatcher.dispatch("denied")
    dispatcher.dispatch("danger")
    assert called == ["allowed"]
    assert finished == [("allowed", 42)]
    assert [item[0] for item in blocked] == ["denied", "danger"]


def test_action_dispatcher_reports_callback_exceptions():
    registry = ActionRegistry()
    registry.register(_spec("explode", callback=lambda: 1 / 0))
    dispatcher = ActionDispatcher(registry)
    failures = []
    dispatcher.action_failed.connect(lambda *args: failures.append(args))
    dispatcher.dispatch("explode")
    assert failures[0][0] == "explode"
    assert failures[0][1] == "ZeroDivisionError"


def test_action_dispatcher_rejects_reentrant_duplicate_execution():
    registry = ActionRegistry()
    dispatcher = ActionDispatcher(registry)
    blocked = []
    dispatcher.action_blocked.connect(lambda *args: blocked.append(args))
    dispatcher._active.add("test.open")
    dispatcher.dispatch("test.open")
    assert blocked and blocked[0][0] == "test.open"


def test_action_registry_snapshot_never_exposes_callback_objects():
    registry = ActionRegistry()
    registry.register(_spec("safe"))
    snapshot = registry.snapshot()
    assert snapshot["count"] == 1
    assert "callback" not in snapshot["actions"][0]
    assert "metadata" not in snapshot["actions"][0]


def test_action_registry_search_can_include_hidden_actions_explicitly():
    registry = ActionRegistry()
    registry.register(_spec("hidden", visible=False))
    assert registry.find() == []
    assert [item.action_id for item in registry.find(visible_only=False)] == ["hidden"]



def test_action_metadata_is_immutable_after_registration():
    item = _spec(metadata={"scope": "workspace"})
    with pytest.raises(TypeError):
        item.metadata["scope"] = "global"


def test_operation_ledger_does_not_retain_mutable_input_references():
    ledger = OperationLedger()
    original = TaskProgress("job", "Job")
    ledger.add(original)
    original.message = "mutated externally"
    assert ledger.get("job").message == ""


def test_action_execution_can_be_cancelled_from_queue():
    run = ActionExecution("job.cancel")
    run.transition(ActionPhase.QUEUED)
    result = run.cancel("user cancelled")
    assert result.phase is ActionPhase.CANCELLED
    assert result.error_message == ""
