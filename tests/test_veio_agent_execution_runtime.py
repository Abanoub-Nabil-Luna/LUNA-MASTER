# -*- coding: utf-8 -*-
"""Integration tests for the composed durable autonomous-agent runtime."""
from __future__ import annotations

import threading

import pytest

from modules.core.agents.agent_task_lifecycle import AgentTaskLifecycle
from modules.core.agents.luna_task_orchestrator import (
    STATE_NEEDS_RECONCILIATION,
    TaskExecutionInterrupted,
)
from modules.core.agents.veio_agent_execution_runtime import (
    AgentExecutionRuntime,
    AgentExecutionRuntimeError,
)
from modules.host.veio_background_host import BackgroundHost


def _runtime(tmp_path, executor):
    host = BackgroundHost(store_dir=tmp_path / "host")
    lifecycle = AgentTaskLifecycle(store_path=tmp_path / "lifecycle.sqlite3")
    runtime = AgentExecutionRuntime(
        host=host,
        lifecycle=lifecycle,
        store_dir=tmp_path / "agent_execution",
        executor=executor,
    )
    return host, lifecycle, runtime


def _approve_pending(host):
    rows = host.approvals.list(status="pending")
    assert len(rows) == 1
    host.approvals.resolve(rows[0]["id"], True, "test approval")
    return rows[0]


def test_runtime_composes_host_services_and_runs_only_after_approval(tmp_path):
    calls = []

    def executor(step):
        calls.append(step.id)
        assert step.payload["task"] == "افحص المشكلة ثم تحقق من الإصلاح"
        return "النتيجة التي اجتازت التحقق"

    host, lifecycle, runtime = _runtime(tmp_path, executor)
    assert host.orchestrator_attached()
    assert runtime.orchestrator._runner is host.durable
    assert runtime.orchestrator._approvals is host.approvals
    assert runtime.orchestrator._bus is host.bus

    handle = runtime.submit_request(
        goal="افحص المشكلة ثم تحقق من الإصلاح",
        payload={
            "task": "افحص المشكلة ثم تحقق من الإصلاح",
            "context": "سياق المحادثة",
            "session_id": "session-42",
        },
    )
    assert handle["task_id"]
    assert host._wake_event.is_set()

    waiting = runtime.orchestrator.run_pending(limit=1)
    assert waiting[0]["state"] == "waiting_approval"
    assert calls == []

    approval = _approve_pending(host)
    assert approval["permission"] == "plugin_execute"
    completed = runtime.orchestrator.run_pending(limit=1)
    assert completed[0]["state"] == "completed"
    assert completed[0]["verified"] is True
    assert calls == [f'{handle["task_id"]}-step-1']

    durable = host.durable.get(handle["task_id"])
    assert durable["state"] == "completed"
    assert durable["steps"][0]["result"] == "النتيجة التي اجتازت التحقق"
    assert durable["steps"][0]["payload"]["session_id"] == "session-42"
    assert host.approvals.get(approval["id"])["status"] == "consumed"
    lifecycle.close()


def test_runtime_does_not_execute_denied_request(tmp_path):
    calls = []
    host, lifecycle, runtime = _runtime(tmp_path, lambda step: calls.append(step.id) or "unexpected")
    handle = runtime.submit_request(
        goal="نفذ إجراء يحتاج موافقة",
        payload={"task": "نفذ إجراء يحتاج موافقة"},
    )
    runtime.orchestrator.run_pending(limit=1)
    rows = host.approvals.list(status="pending")
    assert len(rows) == 1
    host.approvals.resolve(rows[0]["id"], False, "denied in test")
    outcome = runtime.orchestrator.run_pending(limit=1)
    assert outcome[0]["state"] == "denied"
    assert calls == []
    assert host.durable.get(handle["task_id"])["state"] == "cancelled"
    lifecycle.close()


def test_interrupted_external_agent_task_is_parked_for_reconciliation(tmp_path):
    def interrupted(_step):
        raise TaskExecutionInterrupted()

    host, lifecycle, runtime = _runtime(tmp_path, interrupted)
    handle = runtime.submit_request(
        goal="نفذ مهمة مستقلة طويلة",
        payload={"task": "نفذ مهمة مستقلة طويلة"},
    )
    runtime.orchestrator.run_pending(limit=1)
    _approve_pending(host)
    outcome = runtime.orchestrator.run_pending(limit=1)

    assert outcome[0]["state"] == STATE_NEEDS_RECONCILIATION
    durable = host.durable.get(handle["task_id"])
    assert durable["reconciliation_required"]
    assert len(runtime.ledger.unresolved()) == 1
    assert any(
        event.name == "task.needs_reconciliation"
        and event.payload["task_id"] == handle["task_id"]
        for event in host.bus.history()
    )
    lifecycle.close()


@pytest.mark.parametrize("payload", [None, [], "not-json", {"bad": object()}])
def test_runtime_rejects_non_json_payloads(tmp_path, payload):
    _host, lifecycle, runtime = _runtime(tmp_path, lambda _step: "unused")
    with pytest.raises(AgentExecutionRuntimeError):
        runtime.submit_request(goal="طلب", payload=payload)
    lifecycle.close()


def test_runtime_rejects_oversized_payload(tmp_path):
    _host, lifecycle, runtime = _runtime(tmp_path, lambda _step: "unused")
    with pytest.raises(AgentExecutionRuntimeError):
        runtime.submit_request(
            goal="طلب",
            payload={"task": "x" * (60 * 1024)},
        )
    lifecycle.close()


def test_cancel_revokes_pending_task_approval_and_cancels_durable_task(tmp_path):
    host, lifecycle, runtime = _runtime(tmp_path, lambda _step: "must not run")
    handle = runtime.submit_request(
        goal="مهمة سيتم إلغاؤها",
        payload={"task": "مهمة سيتم إلغاؤها"},
    )
    runtime.orchestrator.run_pending(limit=1)
    pending = host.approvals.list(status="pending")
    assert len(pending) == 1
    assert pending[0]["source"].startswith(f'task:{handle["task_id"]}:')

    outcome = runtime.cancel(handle["task_id"], "cancelled in test")

    assert outcome["runner_cancelled"] is True
    assert outcome["cancelled_approvals"] == [pending[0]["id"]]
    assert host.approvals.get(pending[0]["id"])["status"] == "cancelled"
    assert host.durable.get(handle["task_id"])["state"] == "cancelled"
    lifecycle.close()


def test_user_cancel_during_external_execution_stays_cancelled_after_restart(tmp_path):
    entered = threading.Event()
    release = threading.Event()

    def executor(_step):
        entered.set()
        assert release.wait(3.0)
        raise TaskExecutionInterrupted()

    host, lifecycle, runtime = _runtime(tmp_path, executor)
    handle = runtime.submit_request(
        goal="مهمة طويلة قابلة للإلغاء",
        payload={"task": "مهمة طويلة قابلة للإلغاء"},
    )
    runtime.orchestrator.run_pending(limit=1)
    _approve_pending(host)

    outcomes = []
    worker = threading.Thread(
        target=lambda: outcomes.extend(runtime.orchestrator.run_pending(limit=1))
    )
    worker.start()
    try:
        assert entered.wait(2.0)
        cancelled = runtime.cancel(handle["task_id"], "explicit user cancellation")
        assert cancelled["runner_cancelled"] is True
        assert not [
            event for event in host.bus.history()
            if event.name == 'task.cancelled'
        ], 'a running task is not terminal until its executor settles'
    finally:
        release.set()
        worker.join(3.0)

    assert not worker.is_alive()
    assert outcomes[0]["state"] == "cancelled_needs_reconciliation"
    durable = host.durable.get(handle["task_id"])
    assert durable["cancel_requested"] is True
    assert durable["reconciliation_required"]
    assert runtime.queue.contains(handle["task_id"]) is False
    assert len([
        event for event in host.bus.history()
        if event.name == 'task.cancelled'
    ]) == 1
    lifecycle.close()

    # A new host/runtime must not re-enqueue or re-execute a user-cancelled
    # task whose external effect was interrupted before its outcome checkpoint.
    fresh_host = BackgroundHost(store_dir=tmp_path / "host")
    fresh_lifecycle = AgentTaskLifecycle(
        store_path=tmp_path / "lifecycle.sqlite3"
    )
    fresh_runtime = AgentExecutionRuntime(
        host=fresh_host,
        lifecycle=fresh_lifecycle,
        store_dir=tmp_path / "agent_execution",
        executor=lambda _step: pytest.fail("cancelled work must never be replayed"),
    )
    summary = fresh_runtime.orchestrator.recover()

    assert summary["cancelled_pending_reconciliation"] == [{
        "task_id": handle["task_id"],
        "reconciliation_required": durable["reconciliation_required"],
    }]
    assert fresh_runtime.queue.contains(handle["task_id"]) is False
    assert fresh_runtime.status(handle["task_id"])["durable"]["cancel_requested"] is True
    assert fresh_runtime.orchestrator.run_pending(limit=1) == []
    fresh_lifecycle.close()
