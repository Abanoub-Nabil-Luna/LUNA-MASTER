# -*- coding: utf-8 -*-
"""Composition root for durable, approval-gated VEIO agent requests.

The runtime deliberately reuses the BackgroundHost's EventBus, DurableRunner,
PermissionManager and ApprovalInbox. It does not create parallel stores or
permission state.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable

from modules.core.agents.agent_priority_queue import (
    AgentPriorityQueue,
    MAX_PRIORITY,
    MIN_PRIORITY,
)
from modules.core.agents.luna_effect_ledger import EffectLedger
from modules.core.agents.luna_task_orchestrator import AgentTaskOrchestrator


MAX_REQUEST_PAYLOAD_BYTES = 56 * 1024

class AgentExecutionRuntimeError(RuntimeError):
    """Raised when the durable agent runtime cannot safely accept a request."""


class AgentExecutionRuntime:
    """Bind ordinary user requests to the shared durable task pipeline."""

    def __init__(
        self,
        *,
        host: Any,
        lifecycle: Any,
        store_dir: str | Path,
        executor: Callable[[Any], str],
        verifier: Callable[[dict, dict], tuple[bool, str]] | None = None,
        queue_size: int = 200,
    ) -> None:
        required = ("bus", "durable", "approvals", "attach_orchestrator")
        missing = [name for name in required if not hasattr(host, name)]
        if missing:
            raise AgentExecutionRuntimeError(
                f"background host is missing required services: {', '.join(missing)}"
            )
        if lifecycle is None or not callable(executor):
            raise AgentExecutionRuntimeError("a lifecycle journal and executor are required")

        self.host = host
        self.store_dir = Path(store_dir).expanduser()
        self.queue = AgentPriorityQueue(max_size=queue_size)
        self.ledger = EffectLedger(self.store_dir / "effects.json")
        self.orchestrator = AgentTaskOrchestrator(
            bus=host.bus,
            runner=host.durable,
            lifecycle=lifecycle,
            approvals=host.approvals,
            ledger=self.ledger,
            store_dir=self.store_dir / "orchestrator",
            queue=self.queue,
            verifier=verifier,
        )
        self.orchestrator.bind_executor(executor)
        host.attach_orchestrator(self.orchestrator)

    def submit_request(
        self,
        *,
        goal: str,
        payload: dict,
        priority: int = 4,
        mode: str = "tools",
    ) -> dict:
        """Persist a user request and queue it behind a one-task approval."""
        goal_text = str(goal or "").strip()
        if not goal_text:
            raise AgentExecutionRuntimeError("task goal is required")
        if len(goal_text) > 500:
            goal_text = goal_text[:500]
        if type(payload) is not dict:
            raise AgentExecutionRuntimeError("task payload must be a JSON object")
        try:
            encoded = json.dumps(
                payload, ensure_ascii=False, allow_nan=False, separators=(",", ":")
            ).encode("utf-8")
        except (TypeError, ValueError, UnicodeError, RecursionError):
            raise AgentExecutionRuntimeError("task payload must contain finite JSON data") from None
        if len(encoded) > MAX_REQUEST_PAYLOAD_BYTES:
            raise AgentExecutionRuntimeError(
                f"task payload exceeds {MAX_REQUEST_PAYLOAD_BYTES} bytes"
            )
        try:
            priority_value = int(priority)
        except (TypeError, ValueError, OverflowError):
            raise AgentExecutionRuntimeError("task priority must be an integer") from None
        if not MIN_PRIORITY <= priority_value <= MAX_PRIORITY:
            raise AgentExecutionRuntimeError("task priority must be between 1 and 9")

        handle = self.orchestrator.submit(
            goal_text,
            [{
                "name": "Run the requested VEIO agent task",
                "payload": payload,
                "external": True,
                "permission": "plugin_execute",
                "target": "VEIO local autonomous agent",
            }],
            priority=priority_value,
            mode=mode,
        )
        wake = getattr(self.host, "wake", None)
        if callable(wake):
            wake()
        return handle

    def cancel(self, task_id: str, reason: str = "user requested cancellation") -> dict:
        """Cancel queue/runner and revoke any still-pending approval for this task."""
        tid = str(task_id or "").strip()
        safe_reason = str(reason or "user requested cancellation")[:300]
        cancelled_approvals = []
        for request in self.host.approvals.list():
            if request.get("status") not in {"pending", "approved"}:
                continue
            source = str(request.get("source") or "")
            if source.startswith(f"task:{tid}:"):
                try:
                    self.host.approvals.cancel(request["id"], safe_reason)
                    cancelled_approvals.append(str(request["id"]))
                except Exception:
                    # The task remains cancelled/reconciliation-gated; never
                    # claim an unused central grant was revoked when revoke failed.
                    continue
        outcome = self.orchestrator.cancel(tid, safe_reason)
        outcome["cancelled_approvals"] = cancelled_approvals
        wake = getattr(self.host, "wake", None)
        if callable(wake):
            wake()
        return outcome

    def status(self, task_id: str) -> dict:
        return self.orchestrator.status(str(task_id))

    def overview(self) -> dict:
        return self.orchestrator.overview()


__all__ = ["AgentExecutionRuntime", "AgentExecutionRuntimeError", "MAX_REQUEST_PAYLOAD_BYTES"]
