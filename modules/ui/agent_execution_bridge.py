# -*- coding: utf-8 -*-
"""Qt-safe bridge between the autonomous task host and the desktop UI.

Background workers only emit signals. Dialogs, chat widgets and task result
notifications are handled by slots on the bridge object's UI thread.
"""
from __future__ import annotations

import threading
from typing import Callable

from PySide6.QtCore import QObject, Signal, Slot


class AgentExecutionBridge(QObject):
    confirmationRequested = Signal(object, str)
    approvalRequested = Signal(str, str, str)
    progressRequested = Signal(str, str, str)
    resultRequested = Signal(str, str, str)
    failureRequested = Signal(str, str, str)

    def __init__(
        self,
        *,
        confirm: Callable[[str], bool],
        resolve_approval: Callable[[str, bool], None],
        on_progress: Callable[[str, str, str], None],
        on_result: Callable[[str, str, str], None],
        on_failure: Callable[[str, str, str], None],
        parent=None,
    ) -> None:
        super().__init__(parent)
        if not all(callable(value) for value in (
            confirm, resolve_approval, on_progress, on_result, on_failure
        )):
            raise TypeError("all agent execution bridge callbacks must be callable")
        self._confirm = confirm
        self._resolve_approval = resolve_approval
        self._on_progress = on_progress
        self._on_result = on_result
        self._on_failure = on_failure
        self.confirmationRequested.connect(self._handle_confirmation)
        self.approvalRequested.connect(self._handle_approval)
        self.progressRequested.connect(self._handle_progress)
        self.resultRequested.connect(self._handle_result)
        self.failureRequested.connect(self._handle_failure)

    def ask_confirmation(
        self,
        prompt: str,
        *,
        timeout: float = 180.0,
        should_stop: Callable[[], bool] | None = None,
    ) -> bool:
        """Request a UI decision from a worker thread without touching Qt widgets."""
        ticket = {"event": threading.Event(), "approved": False}
        self.confirmationRequested.emit(ticket, str(prompt))
        deadline = max(0.1, float(timeout))
        elapsed = 0.0
        while elapsed < deadline:
            if ticket["event"].wait(0.25):
                return bool(ticket["approved"])
            elapsed += 0.25
            if callable(should_stop) and should_stop():
                ticket["cancelled"] = True
                return False
        ticket["cancelled"] = True
        return False

    @Slot(object, str)
    def _handle_confirmation(self, ticket: object, prompt: str) -> None:
        if not isinstance(ticket, dict):
            return
        try:
            if ticket.get("cancelled"):
                return
            ticket["approved"] = bool(self._confirm(prompt))
        except Exception:
            ticket["approved"] = False
        finally:
            event = ticket.get("event")
            if isinstance(event, threading.Event):
                event.set()

    @Slot(str, str, str)
    def _handle_approval(self, request_id: str, task_id: str, prompt: str) -> None:
        try:
            approved = bool(self._confirm(prompt))
        except Exception:
            approved = False
        try:
            self._resolve_approval(str(request_id), approved)
        except Exception:
            # The caller audits failure and the inbox remains fail-closed.
            return

    @Slot(str, str, str)
    def _handle_progress(self, task_id: str, session_id: str, message: str) -> None:
        try:
            self._on_progress(str(task_id), str(session_id), str(message))
        except Exception:
            return

    @Slot(str, str, str)
    def _handle_result(self, task_id: str, session_id: str, result: str) -> None:
        try:
            self._on_result(str(task_id), str(session_id), str(result))
        except Exception:
            return

    @Slot(str, str, str)
    def _handle_failure(self, task_id: str, session_id: str, reason: str) -> None:
        try:
            self._on_failure(str(task_id), str(session_id), str(reason))
        except Exception:
            return


__all__ = ["AgentExecutionBridge"]
