"""Application-level owner for shared desktop interaction services.

The runtime deliberately owns in-memory UI coordination only. It does not
replace VEIO permissions, persistence, domain services, or the main window.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from hashlib import sha256
from typing import Any, Callable

from PySide6.QtCore import QObject

from .action_bindings import ActionBinder
from .interaction_core import (
    ActionDispatcher,
    ActionRegistry,
    ActionSpec,
    OperationLedger,
    UiTaskRunner,
)
from .notifications import NotificationStore
from .page_state import PageStateStore
from .search import SearchHistory
from .window_manager import WindowStateStore
from .workspace import WorkspaceLayoutStore


class UiRuntimeClosedError(RuntimeError):
    """Raised when a caller tries to use a closed UI runtime."""


class UiInteractionRuntime(QObject):
    """Own shared UI registries and safely route command-palette callbacks."""

    def __init__(
        self,
        parent: QObject | None = None,
        *,
        permission_check: Callable[[ActionSpec], bool] | None = None,
        confirmation: Callable[[ActionSpec], bool] | None = None,
        max_operations: int = 100,
        max_notifications: int = 500,
        max_search_history: int = 30,
    ) -> None:
        super().__init__(parent)
        self.actions = ActionRegistry()
        self.dispatcher = ActionDispatcher(
            self.actions,
            self,
            permission_check=permission_check,
            confirmation=confirmation or (
                lambda spec: not (spec.destructive or spec.confirmation)
            ),
        )
        self.bindings = ActionBinder(self.actions, self.dispatcher, self)
        self.tasks = UiTaskRunner(self)
        self.operations = OperationLedger(max_items=max_operations)
        self.notifications = NotificationStore(max_items=max_notifications)
        self.page_states = PageStateStore()
        self.search_history = SearchHistory(max_items=max_search_history)
        self.window_states = WindowStateStore()
        self.workspace_layouts = WorkspaceLayoutStore()
        self._command_ids: tuple[str, ...] = ()
        self._closed = False

    @property
    def closed(self) -> bool:
        return self._closed

    def bind_commands(
        self, commands: Iterable[Mapping[str, Any]]
    ) -> list[dict[str, Any]]:
        """Register palette actions and return UI rows routed through the dispatcher.

        The caller retains ownership of the original callback and presentation
        fields. A deterministic identifier keeps refreshes idempotent.
        Validation completes before the registry is changed.
        """
        self._ensure_open()
        rows: list[dict[str, Any]] = []
        specs: list[ActionSpec] = []
        current_ids: list[str] = []
        for index, raw in enumerate(commands):
            command = dict(raw)
            title = str(command.get("label") or "").strip()
            callback = command.get("run")
            if not title or not callable(callback):
                raise ValueError("each command requires a label and callable run action")
            category = str(command.get("section") or "عام").strip() or "عام"
            identity = f"{index}\\0{category}\\0{title}"
            action_id = "palette:" + sha256(identity.encode("utf-8")).hexdigest()[:24]
            keywords = command.get("keywords") or ()
            if isinstance(keywords, str):
                keywords = tuple(part for part in keywords.split() if part)
            else:
                keywords = tuple(keywords)
            specs.append(ActionSpec(
                action_id=action_id,
                title=title,
                callback=callback,
                description=str(command.get("description") or command.get("hint") or ""),
                category=category,
                keywords=keywords,
                shortcut=str(command.get("shortcut") or command.get("hint") or ""),
                destructive=bool(command.get("destructive", False)),
                confirmation=str(command.get("confirmation") or ""),
                enabled=bool(command.get("enabled", True)),
                visible=bool(command.get("visible", True)),
                allow_concurrent=bool(command.get("allow_concurrent", False)),
                metadata={"source": "command_palette", "index": index},
            ))
            current_ids.append(action_id)
            row = dict(command)
            row["run"] = lambda key=action_id: self.dispatcher.dispatch(key)
            row["action_id"] = action_id
            rows.append(row)

        if len(current_ids) != len(set(current_ids)):
            raise ValueError("duplicate command identities in palette")
        self.actions.register_many(specs, replace_existing=True)
        current = set(current_ids)
        for old_id in self._command_ids:
            if old_id not in current:
                self.actions.unregister(old_id)
        self._command_ids = tuple(current_ids)
        return rows

    def dispatch(self, action_id: str, *args: Any, **kwargs: Any) -> str:
        self._ensure_open()
        return self.dispatcher.dispatch(action_id, *args, **kwargs)

    def snapshot(self) -> dict[str, Any]:
        """Return counts only; never serialize callbacks or user-entered content."""
        return {
            "closed": self._closed,
            "registered_actions": len(self.actions.find(visible_only=False)),
            "palette_actions": len(self._command_ids),
            "bound_controls": self.bindings.snapshot()["binding_count"],
            "active_tasks": len(self.tasks.active_ids()),
            "operations": len(self.operations.list()),
            "notifications": self.notifications.counts(),
            "search_history_items": len(self.search_history.list()),
            "saved_window_states": len(self.window_states.snapshot()),
            "saved_workspace_layouts": len(self.workspace_layouts.snapshot()),
        }

    def shutdown(self, reason: str = "application shutdown") -> int:
        """Stop accepting new work and request cooperative cancellation."""
        if self._closed:
            return 0
        self._closed = True
        cancelled = self.tasks.cancel_all(reason)
        self.bindings.close()
        for action_id in self._command_ids:
            self.actions.unregister(action_id)
        self._command_ids = ()
        return cancelled

    def _ensure_open(self) -> None:
        if self._closed:
            raise UiRuntimeClosedError("UI interaction runtime is closed")


__all__ = ["UiInteractionRuntime", "UiRuntimeClosedError"]
