"""Undo/redo command stack and privacy-aware action history UI."""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from enum import Enum
from threading import RLock
from types import MappingProxyType
from typing import Any, Callable, Iterable, Mapping, Protocol
from weakref import ref as weakref_ref
from uuid import uuid4

from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget,
)

from .accessibility import AccessibilityContract, apply_accessibility_contract
from .controls import EmptyState, FilterBar, ListRow, SearchField, StatusBadge


class CommandError(RuntimeError):
    """Base undo/redo failure."""


class CommandPhase(str, Enum):
    EXECUTED = "executed"
    UNDONE = "undone"
    FAILED = "failed"


class ActionOutcome(str, Enum):
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"
    UNDONE = "undone"


class Undoable(Protocol):
    command_id: str
    label: str
    def undo(self) -> Any: ...
    def redo(self) -> Any: ...


@dataclass(frozen=True, slots=True)
class UndoCommand:
    command_id: str
    label: str
    execute: Callable[[], Any] = field(compare=False, repr=False)
    undo_callback: Callable[[], Any] = field(compare=False, repr=False)
    redo_callback: Callable[[], Any] | None = field(default=None, compare=False, repr=False)
    metadata: Mapping[str, Any] = field(default_factory=dict, compare=False)

    def __post_init__(self) -> None:
        key = str(self.command_id or "").strip()
        if not key or not str(self.label or "").strip():
            raise ValueError("command id and label are required")
        if not callable(self.execute) or not callable(self.undo_callback):
            raise TypeError("execute and undo callbacks are required")
        if self.redo_callback is not None and not callable(self.redo_callback):
            raise TypeError("redo callback must be callable")
        object.__setattr__(self, "command_id", key)
        object.__setattr__(self, "label", str(self.label).strip())
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata or {})))

    def run(self) -> Any:
        return self.execute()

    def undo(self) -> Any:
        return self.undo_callback()

    def redo(self) -> Any:
        return (self.redo_callback or self.execute)()


@dataclass(frozen=True, slots=True)
class CompositeCommand:
    command_id: str
    label: str
    commands: tuple[Undoable, ...]

    def run(self) -> None:
        return None

    def undo(self) -> None:
        undone: list[Undoable] = []
        try:
            for command in reversed(self.commands):
                command.undo()
                undone.append(command)
        except Exception:
            for command in reversed(undone):
                command.redo()
            raise

    def redo(self) -> None:
        redone: list[Undoable] = []
        try:
            for command in self.commands:
                command.redo()
                redone.append(command)
        except Exception:
            for command in reversed(redone):
                command.undo()
            raise


class CommandStack(QObject):
    """Bounded undo/redo stack with atomic composite groups."""

    changed = Signal(bool, bool, str, str)
    command_executed = Signal(str)
    command_undone = Signal(str)
    command_redone = Signal(str)
    command_failed = Signal(str, str)
    group_changed = Signal(bool, str)

    def __init__(self, parent=None, *, max_depth: int = 100) -> None:
        super().__init__(parent)
        self._max_depth = max(1, int(max_depth))
        self._undo: list[Undoable] = []
        self._redo: list[Undoable] = []
        self._groups: list[tuple[str, list[Undoable]]] = []
        self._busy = False
        self._lock = RLock()

    @property
    def can_undo(self) -> bool:
        return bool(self._undo) and not self._groups and not self._busy

    @property
    def can_redo(self) -> bool:
        return bool(self._redo) and not self._groups and not self._busy

    @property
    def undo_label(self) -> str:
        return self._undo[-1].label if self._undo else ""

    @property
    def redo_label(self) -> str:
        return self._redo[-1].label if self._redo else ""

    @property
    def busy(self) -> bool:
        return self._busy

    def push(self, command: UndoCommand, *, execute: bool = True) -> bool:
        if not isinstance(command, UndoCommand):
            raise TypeError("push expects UndoCommand")
        with self._lock:
            if self._busy:
                raise CommandError("command stack is busy")
            self._busy = True
        try:
            if execute:
                command.run()
        except Exception as error:
            self.command_failed.emit(command.command_id, type(error).__name__ + ": " + str(error))
            return False
        finally:
            with self._lock:
                self._busy = False
        with self._lock:
            if self._groups:
                self._groups[-1][1].append(command)
            else:
                self._undo.append(command)
                del self._undo[:-self._max_depth]
                self._redo.clear()
        self.command_executed.emit(command.command_id)
        self._emit_changed()
        return True

    def undo(self) -> bool:
        with self._lock:
            if not self.can_undo:
                return False
            command = self._undo.pop()
            self._busy = True
        try:
            command.undo()
        except Exception as error:
            with self._lock:
                self._undo.append(command)
            self.command_failed.emit(command.command_id, type(error).__name__ + ": " + str(error))
            self._emit_changed()
            return False
        finally:
            with self._lock:
                self._busy = False
        with self._lock:
            self._redo.append(command)
        self.command_undone.emit(command.command_id)
        self._emit_changed()
        return True

    def redo(self) -> bool:
        with self._lock:
            if not self.can_redo:
                return False
            command = self._redo.pop()
            self._busy = True
        try:
            command.redo()
        except Exception as error:
            with self._lock:
                self._redo.append(command)
            self.command_failed.emit(command.command_id, type(error).__name__ + ": " + str(error))
            self._emit_changed()
            return False
        finally:
            with self._lock:
                self._busy = False
        with self._lock:
            self._undo.append(command)
            del self._undo[:-self._max_depth]
        self.command_redone.emit(command.command_id)
        self._emit_changed()
        return True

    def begin_group(self, label: str) -> None:
        title = str(label or "").strip()
        if not title:
            raise ValueError("command group label is required")
        if self._busy:
            raise CommandError("cannot begin a group while executing")
        self._groups.append((title, []))
        self.group_changed.emit(True, title)
        self._emit_changed()

    def end_group(self) -> bool:
        if not self._groups:
            raise CommandError("no command group is active")
        label, commands = self._groups.pop()
        if not commands:
            self.group_changed.emit(bool(self._groups), self._groups[-1][0] if self._groups else "")
            self._emit_changed()
            return False
        composite = CompositeCommand(uuid4().hex, label, tuple(commands))
        if self._groups:
            self._groups[-1][1].append(composite)
        else:
            self._undo.append(composite)
            del self._undo[:-self._max_depth]
            self._redo.clear()
        self.group_changed.emit(bool(self._groups), self._groups[-1][0] if self._groups else "")
        self._emit_changed()
        return True

    def abort_group(self) -> bool:
        if not self._groups:
            return False
        label, commands = self._groups.pop()
        errors = []
        for command in reversed(commands):
            try:
                command.undo()
            except Exception as error:
                errors.append(error)
        self.group_changed.emit(bool(self._groups), self._groups[-1][0] if self._groups else "")
        self._emit_changed()
        if errors:
            raise CommandError(f"failed to rollback {len(errors)} command(s) in {label}")
        return True

    def clear(self) -> None:
        if self._busy or self._groups:
            raise CommandError("cannot clear while executing or grouping commands")
        self._undo.clear()
        self._redo.clear()
        self._emit_changed()

    def snapshot(self) -> dict[str, Any]:
        return {
            "can_undo": self.can_undo,
            "can_redo": self.can_redo,
            "undo_label": self.undo_label,
            "redo_label": self.redo_label,
            "undo_depth": len(self._undo),
            "redo_depth": len(self._redo),
            "group_depth": len(self._groups),
            "busy": self._busy,
        }

    def _emit_changed(self) -> None:
        self.changed.emit(
            self.can_undo, self.can_redo, self.undo_label, self.redo_label,
        )


@dataclass(frozen=True, slots=True)
class ActionRecord:
    record_id: str
    action_id: str
    title: str
    outcome: ActionOutcome
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    finished_at: str = ""
    source: str = ""
    duration_ms: int = 0
    error_type: str = ""
    error_message: str = ""
    metadata: Mapping[str, Any] = field(default_factory=dict, compare=False)

    def __post_init__(self) -> None:
        if not str(self.record_id or "").strip() or not str(self.action_id or "").strip():
            raise ValueError("action record id and action id are required")
        if not str(self.title or "").strip():
            raise ValueError("action title is required")
        object.__setattr__(self, "outcome", ActionOutcome(self.outcome))
        object.__setattr__(self, "metadata", MappingProxyType(_redact_metadata(self.metadata)))


def _redact_metadata(values: Mapping[str, Any] | None) -> dict[str, Any]:
    sensitive = ("password", "token", "secret", "api_key", "authorization", "credential")
    result = {}
    for key, value in dict(values or {}).items():
        if any(marker in str(key).casefold() for marker in sensitive):
            result[str(key)] = "[REDACTED]"
        elif isinstance(value, Mapping):
            result[str(key)] = _redact_metadata(value)
        else:
            result[str(key)] = value
    return result


class ActionHistoryStore:
    """Bounded action timeline with searchable status and redacted metadata."""

    def __init__(self, max_records: int = 1000) -> None:
        self._max_records = max(10, int(max_records))
        self._records: dict[str, ActionRecord] = {}
        self._order: list[str] = []
        self._listeners: dict[str, Callable[[ActionRecord], Any]] = {}
        self._revision = 0
        self._lock = RLock()

    @property
    def revision(self) -> int:
        with self._lock:
            return self._revision

    def add(
        self, action_id: str, title: str, *,
        outcome: ActionOutcome | str = ActionOutcome.RUNNING,
        source: str = "", metadata: Mapping[str, Any] | None = None,
        record_id: str | None = None,
    ) -> ActionRecord:
        record = ActionRecord(
            record_id or uuid4().hex, str(action_id), str(title),
            ActionOutcome(outcome), source=str(source),
            metadata=metadata or {},
        )
        with self._lock:
            if record.record_id in self._records:
                raise ValueError("duplicate action record id")
            self._records[record.record_id] = record
            self._order.insert(0, record.record_id)
            while len(self._order) > self._max_records:
                removed = self._order.pop()
                self._records.pop(removed, None)
            self._revision += 1
            listeners = tuple(self._listeners.values())
        self._notify(listeners, record)
        return record

    def update(
        self, record_id: str, outcome: ActionOutcome | str, *,
        duration_ms: int | None = None, error_type: str = "",
        error_message: str = "",
    ) -> ActionRecord:
        key = str(record_id)
        with self._lock:
            current = self._records[key]
            final = ActionOutcome(outcome)
            record = replace(
                current, outcome=final,
                finished_at=datetime.now(timezone.utc).isoformat(),
                duration_ms=max(0, int(duration_ms if duration_ms is not None else current.duration_ms)),
                error_type=str(error_type),
                error_message=str(error_message),
            )
            self._records[key] = record
            self._revision += 1
            listeners = tuple(self._listeners.values())
        self._notify(listeners, record)
        return record

    def get(self, record_id: str) -> ActionRecord | None:
        with self._lock:
            return self._records.get(str(record_id))

    def list(
        self, *, outcome: ActionOutcome | str | None = None,
        source: str = "", query: str = "", limit: int | None = None,
    ) -> list[ActionRecord]:
        selected = ActionOutcome(outcome) if outcome is not None else None
        needle = str(query or "").casefold().strip()
        with self._lock:
            items = [self._records[key] for key in self._order if key in self._records]
        result = [
            item for item in items
            if (selected is None or item.outcome is selected)
            and (not source or item.source.casefold() == source.casefold())
            and (
                not needle
                or needle in " ".join((
                    item.action_id, item.title, item.source,
                    item.error_message, item.error_type,
                )).casefold()
            )
        ]
        return result[:max(0, int(limit))] if limit is not None else result

    def subscribe(self, callback: Callable[[ActionRecord | None], Any]) -> str:
        if not callable(callback):
            raise TypeError("action history listener must be callable")
        token = uuid4().hex
        with self._lock:
            self._listeners[token] = callback
        return token

    def unsubscribe(self, token: str) -> bool:
        with self._lock:
            return self._listeners.pop(str(token), None) is not None

    def clear(self) -> int:
        with self._lock:
            count = len(self._records)
            self._records.clear()
            self._order.clear()
            self._revision += 1
            listeners = tuple(self._listeners.values())
        self._notify(listeners, None)
        return count

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            revision = self._revision
            items = tuple(self._records[key] for key in self._order if key in self._records)
        return {
            "revision": revision,
            "records": [
                {
                    "record_id": item.record_id,
                    "action_id": item.action_id,
                    "title": item.title,
                    "outcome": item.outcome.value,
                    "created_at": item.created_at,
                    "finished_at": item.finished_at,
                    "source": item.source,
                    "duration_ms": item.duration_ms,
                    "error_type": item.error_type,
                    "error_message": item.error_message,
                    "metadata": dict(item.metadata),
                }
                for item in items
            ],
        }

    @staticmethod
    def _notify(listeners, record: ActionRecord | None) -> None:
        for callback in listeners:
            try:
                callback(record)
            except Exception:
                continue


class UndoRedoBar(QWidget):
    """Toolbar bound to a CommandStack with action labels and state."""

    def __init__(self, stack: CommandStack, parent=None) -> None:
        super().__init__(parent)
        self.stack = stack
        self.undo_button = QPushButton("تراجع", self)
        self.redo_button = QPushButton("إعادة", self)
        self.undo_button.clicked.connect(stack.undo)
        self.redo_button.clicked.connect(stack.redo)
        self.undo_button.setToolTip("تراجع عن آخر إجراء")
        self.redo_button.setToolTip("إعادة آخر إجراء تم التراجع عنه")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.undo_button)
        layout.addWidget(self.redo_button)
        self.stack.changed.connect(self._sync)
        self._sync(stack.can_undo, stack.can_redo, stack.undo_label, stack.redo_label)
        apply_accessibility_contract(
            self,
            AccessibilityContract(name="التراجع والإعادة", description="إدارة سجل تغييرات مساحة العمل", role="toolbar"),
        )

    def _sync(self, can_undo: bool, can_redo: bool, undo_label: str, redo_label: str) -> None:
        self.undo_button.setEnabled(can_undo)
        self.redo_button.setEnabled(can_redo)
        self.undo_button.setToolTip("تراجع عن: " + undo_label if undo_label else "لا توجد تغييرات للتراجع")
        self.redo_button.setToolTip("إعادة: " + redo_label if redo_label else "لا توجد تغييرات للإعادة")


class ActionHistoryRow(ListRow):
    """Compact row for one recorded action."""

    def __init__(self, record: ActionRecord, parent=None) -> None:
        subtitle = " — ".join(
            item for item in (record.source, record.error_message) if item
        )
        super().__init__(record.title, subtitle, parent)
        self.record = record
        self.setProperty("outcome", record.outcome.value)
        self.setAccessibleDescription(
            " — ".join((record.title, record.action_id, record.outcome.value, subtitle))
        )


class ActionHistoryWidget(QWidget):
    """Searchable action timeline with outcome filters and safe diagnostics."""

    record_selected = Signal(object)
    store_changed = Signal()

    def __init__(self, store: ActionHistoryStore, parent=None) -> None:
        super().__init__(parent)
        self.store = store
        self.setObjectName("veioActionHistory")
        self.search = SearchField(
            "ابحث في سجل الإجراءات…", self, delay_ms=160,
            accessible_name="البحث في سجل الإجراءات",
        )
        self.search.query_changed.connect(lambda _value: self.refresh())
        self.filters = FilterBar((
            ("all", "الكل"),
            ("running", "قيد التنفيذ"),
            ("succeeded", "ناجح"),
            ("failed", "فشل"),
            ("cancelled", "ملغي"),
        ), exclusive=True)
        self.filters.set_selected(("all",))
        self.filters.selection_changed.connect(lambda _value: self.refresh())
        self.rows_host = QWidget(self)
        self.rows_layout = QVBoxLayout(self.rows_host)
        self.rows_layout.setContentsMargins(0, 0, 0, 0)
        self.rows_layout.setSpacing(6)
        self.empty = EmptyState("لا يوجد سجل إجراءات", "ستظهر هنا المهام والتغييرات التي نفذها التطبيق")
        self.count_badge = StatusBadge("0 إجراء", self)
        self.scroll = QScrollArea(self)
        self.scroll.setWidgetResizable(True)
        self.scroll.setWidget(self.rows_host)
        layout = QVBoxLayout(self)
        layout.addWidget(self.search)
        layout.addWidget(self.filters)
        layout.addWidget(self.count_badge)
        layout.addWidget(self.empty)
        layout.addWidget(self.scroll, 1)
        self_ref = weakref_ref(self)
        self._subscription = store.subscribe(
            lambda _record: self_ref() and self_ref().store_changed.emit()
        )
        self.store_changed.connect(self.refresh)
        self.destroyed.connect(
            lambda *_args, source=store, token=self._subscription: source.unsubscribe(token)
        )
        self.refresh()
        apply_accessibility_contract(
            self,
            AccessibilityContract(name="سجل الإجراءات", description="مراجعة نتائج المهام والأوامر", role="region"),
        )

    def refresh(self) -> None:
        selected = self.filters.selected()
        outcome = selected[0] if selected and selected[0] != "all" else None
        records = self.store.list(
            outcome=outcome, query=self.search.text(),
        )
        while self.rows_layout.count():
            item = self.rows_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        for record in records:
            row = ActionHistoryRow(record, self.rows_host)
            row.activated.connect(lambda item=record: self.record_selected.emit(item))
            self.rows_layout.addWidget(row)
        self.rows_layout.addStretch(1)
        self.count_badge.setText(f"{len(records)} إجراء")
        self.empty.setVisible(not records)
        self.scroll.setVisible(bool(records))


__all__ = [
    "ActionHistoryRow", "ActionHistoryStore", "ActionHistoryWidget",
    "ActionOutcome", "ActionRecord", "CommandError", "CommandPhase",
    "CommandStack", "CompositeCommand", "UndoCommand", "UndoRedoBar",
]
