"""Shared desktop interaction primitives for VEIO.

This module centralizes action identity, execution lifecycle, cancellation,
stale-result protection, debouncing and background task reporting. It is
presentation-neutral: the application still owns permissions, persistence and
business operations. Qt callbacks are dispatched on the GUI thread; workers
are reserved for explicitly supplied background functions.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from enum import Enum
from threading import Event, RLock
from types import MappingProxyType
from time import monotonic
from typing import Any, Callable, Iterable, Mapping
from uuid import uuid4

from PySide6.QtCore import QObject, QRunnable, QThreadPool, QTimer, Signal, Slot


class InteractionError(RuntimeError):
    """Base error for invalid interaction operations."""


class DuplicateActionError(InteractionError):
    """Raised when an action identifier is already registered."""


class UnknownActionError(InteractionError):
    """Raised when an action identifier cannot be resolved."""


class InvalidTransitionError(InteractionError):
    """Raised when an execution lifecycle transition is not allowed."""


class ActionPhase(str, Enum):
    IDLE = "idle"
    QUEUED = "queued"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"
    BLOCKED = "blocked"


_TERMINAL_PHASES = frozenset({
    ActionPhase.SUCCEEDED, ActionPhase.FAILED,
    ActionPhase.CANCELLED, ActionPhase.BLOCKED,
})
_ALLOWED_TRANSITIONS = {
    ActionPhase.IDLE: {ActionPhase.QUEUED, ActionPhase.RUNNING, ActionPhase.BLOCKED},
    ActionPhase.QUEUED: {ActionPhase.RUNNING, ActionPhase.CANCELLED, ActionPhase.BLOCKED},
    ActionPhase.RUNNING: {
        ActionPhase.SUCCEEDED, ActionPhase.FAILED, ActionPhase.CANCELLED,
    },
    ActionPhase.SUCCEEDED: {ActionPhase.IDLE, ActionPhase.QUEUED},
    ActionPhase.FAILED: {ActionPhase.IDLE, ActionPhase.QUEUED},
    ActionPhase.CANCELLED: {ActionPhase.IDLE, ActionPhase.QUEUED},
    ActionPhase.BLOCKED: {ActionPhase.IDLE, ActionPhase.QUEUED},
}


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def _clean_identifier(value: Any) -> str:
    text = str(value or "").strip()
    if not text or len(text) > 160:
        raise ValueError("action id must contain 1..160 characters")
    if any(ord(char) < 32 for char in text):
        raise ValueError("action id cannot contain control characters")
    return text


@dataclass(frozen=True, slots=True)
class ActionSpec:
    """Immutable description of an application-owned action."""

    action_id: str
    title: str
    callback: Callable[..., Any] = field(compare=False, repr=False)
    description: str = ""
    category: str = "عام"
    keywords: tuple[str, ...] = ()
    shortcut: str = ""
    destructive: bool = False
    confirmation: str = ""
    permission: str = ""
    enabled: bool = True
    visible: bool = True
    allow_concurrent: bool = False
    metadata: Mapping[str, Any] = field(default_factory=dict, compare=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "action_id", _clean_identifier(self.action_id))
        title = str(self.title or "").strip()
        if not title:
            raise ValueError("action title is required")
        if not callable(self.callback):
            raise TypeError("action callback must be callable")
        object.__setattr__(self, "title", title)
        object.__setattr__(self, "description", str(self.description or "").strip())
        object.__setattr__(self, "category", str(self.category or "عام").strip())
        object.__setattr__(self, "keywords", tuple(
            str(item).strip() for item in self.keywords if str(item).strip()
        ))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata or {})))
        if self.destructive and not self.confirmation.strip():
            object.__setattr__(self, "confirmation", "هل تريد تنفيذ هذا الإجراء؟")

    def search_text(self) -> str:
        return " ".join((
            self.title, self.description, self.category,
            " ".join(self.keywords), self.action_id,
        ))


@dataclass(frozen=True, slots=True)
class ActionEvent:
    action_id: str
    phase: ActionPhase
    execution_id: str
    timestamp: str
    detail: str = ""
    payload: Any = field(default=None, compare=False, repr=False)


@dataclass(frozen=True, slots=True)
class ActionOutcome:
    action_id: str
    execution_id: str
    phase: ActionPhase
    started_at: str
    finished_at: str
    duration_ms: float
    value: Any = field(default=None, compare=False, repr=False)
    error_type: str = ""
    error_message: str = ""

    @property
    def succeeded(self) -> bool:
        return self.phase is ActionPhase.SUCCEEDED


class CancellationToken:
    """Thread-safe cooperative cancellation signal."""

    def __init__(self) -> None:
        self._event = Event()
        self._reason = ""

    def cancel(self, reason: str = "cancelled") -> bool:
        if self._event.is_set():
            return False
        self._reason = str(reason or "cancelled")
        self._event.set()
        return True

    @property
    def cancelled(self) -> bool:
        return self._event.is_set()

    @property
    def reason(self) -> str:
        return self._reason

    def raise_if_cancelled(self) -> None:
        if self.cancelled:
            raise TaskCancelled(self.reason)

    def wait(self, timeout: float | None = None) -> bool:
        return self._event.wait(timeout)


class TaskCancelled(InteractionError):
    """Raised by cooperative workers when their token is cancelled."""


class ActionExecution:
    """A guarded state machine for one invocation of an action."""

    def __init__(self, action_id: str, execution_id: str | None = None) -> None:
        self.action_id = _clean_identifier(action_id)
        self.execution_id = execution_id or uuid4().hex
        self.phase = ActionPhase.IDLE
        self.created_at = _utc_now()
        self.started_at = ""
        self.finished_at = ""
        self.detail = ""
        self.value: Any = None
        self.error_type = ""
        self.error_message = ""
        self._started_clock: float | None = None
        self._lock = RLock()

    def transition(self, phase: ActionPhase, detail: str = "") -> ActionEvent:
        target = ActionPhase(phase)
        with self._lock:
            allowed = _ALLOWED_TRANSITIONS[self.phase]
            if target not in allowed:
                raise InvalidTransitionError(
                    f"{self.action_id}: {self.phase.value} -> {target.value}"
                )
            now = _utc_now()
            if target is ActionPhase.RUNNING:
                self.started_at = now
                self._started_clock = monotonic()
            if target in _TERMINAL_PHASES:
                self.finished_at = now
            self.phase = target
            self.detail = str(detail or "")
            return ActionEvent(
                self.action_id, target, self.execution_id, now, self.detail
            )

    def complete(self, value: Any = None) -> ActionOutcome:
        with self._lock:
            self.value = value
            event = self.transition(ActionPhase.SUCCEEDED)
            return self.outcome()

    def fail(self, error: BaseException) -> ActionOutcome:
        with self._lock:
            self.error_type = type(error).__name__
            self.error_message = str(error)
            self.transition(ActionPhase.FAILED, self.error_type)
            return self.outcome()

    def cancel(self, reason: str = "cancelled") -> ActionOutcome:
        with self._lock:
            self.transition(ActionPhase.CANCELLED, reason)
            return self.outcome()

    def outcome(self) -> ActionOutcome:
        with self._lock:
            start = self._started_clock
            duration = (monotonic() - start) * 1000 if start is not None else 0.0
            return ActionOutcome(
                self.action_id, self.execution_id, self.phase,
                self.started_at or self.created_at,
                self.finished_at or _utc_now(), round(duration, 3),
                self.value, self.error_type, self.error_message,
            )

    def snapshot(self) -> dict[str, Any]:
        outcome = self.outcome()
        return {
            "action_id": self.action_id,
            "execution_id": self.execution_id,
            "phase": self.phase.value,
            "created_at": self.created_at,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "duration_ms": outcome.duration_ms,
            "detail": self.detail,
            "error_type": self.error_type,
            "error_message": self.error_message,
        }


class ActionRegistry:
    """Thread-safe action catalog with stable IDs and event subscriptions."""

    def __init__(self) -> None:
        self._actions: dict[str, ActionSpec] = {}
        self._listeners: dict[str, Callable[[ActionEvent], Any]] = {}
        self._lock = RLock()
        self._revision = 0

    @property
    def revision(self) -> int:
        with self._lock:
            return self._revision

    def register(self, spec: ActionSpec, *, replace_existing: bool = False) -> ActionSpec:
        if not isinstance(spec, ActionSpec):
            raise TypeError("register expects ActionSpec")
        with self._lock:
            if spec.action_id in self._actions and not replace_existing:
                raise DuplicateActionError(spec.action_id)
            self._actions[spec.action_id] = spec
            self._revision += 1
        return spec

    def register_many(
        self, specs: Iterable[ActionSpec], *, replace_existing: bool = False
    ) -> tuple[ActionSpec, ...]:
        batch = tuple(specs)
        ids = [item.action_id for item in batch]
        if len(ids) != len(set(ids)):
            raise DuplicateActionError("duplicate id inside action batch")
        with self._lock:
            collisions = set(ids).intersection(self._actions)
            if collisions and not replace_existing:
                raise DuplicateActionError(", ".join(sorted(collisions)))
            self._actions.update((item.action_id, item) for item in batch)
            if batch:
                self._revision += 1
        return batch

    def update(self, action_id: str, **changes: Any) -> ActionSpec:
        key = _clean_identifier(action_id)
        with self._lock:
            current = self._actions.get(key)
            if current is None:
                raise UnknownActionError(key)
            if "action_id" in changes and changes["action_id"] != key:
                raise ValueError("action id is immutable")
            updated = replace(current, **changes)
            self._actions[key] = updated
            self._revision += 1
            return updated

    def unregister(self, action_id: str) -> bool:
        key = _clean_identifier(action_id)
        with self._lock:
            removed = self._actions.pop(key, None)
            if removed is not None:
                self._revision += 1
            return removed is not None

    def get(self, action_id: str) -> ActionSpec:
        key = _clean_identifier(action_id)
        with self._lock:
            try:
                return self._actions[key]
            except KeyError as error:
                raise UnknownActionError(key) from error

    def find(self, query: str = "", *, visible_only: bool = True) -> list[ActionSpec]:
        needle = str(query or "").strip().casefold()
        with self._lock:
            items = tuple(self._actions.values())
        if visible_only:
            items = tuple(item for item in items if item.visible)
        if not needle:
            return sorted(items, key=lambda item: (item.category.casefold(), item.title.casefold()))
        return sorted(
            (item for item in items if needle in item.search_text().casefold()),
            key=lambda item: (item.category.casefold(), item.title.casefold()),
        )

    def categories(self) -> tuple[str, ...]:
        with self._lock:
            return tuple(sorted({item.category for item in self._actions.values()}))

    def subscribe(self, callback: Callable[[ActionEvent], Any]) -> str:
        if not callable(callback):
            raise TypeError("listener must be callable")
        token = uuid4().hex
        with self._lock:
            self._listeners[token] = callback
        return token

    def unsubscribe(self, token: str) -> bool:
        with self._lock:
            return self._listeners.pop(str(token), None) is not None

    def publish(self, event: ActionEvent) -> None:
        with self._lock:
            listeners = tuple(self._listeners.values())
        for callback in listeners:
            try:
                callback(event)
            except Exception:
                # Observers must never break the action that produced the event.
                continue

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            actions = tuple(self._actions.values())
            revision = self._revision
        return {
            "revision": revision,
            "count": len(actions),
            "categories": sorted({item.category for item in actions}),
            "actions": [
                {
                    "action_id": item.action_id,
                    "title": item.title,
                    "description": item.description,
                    "category": item.category,
                    "shortcut": item.shortcut,
                    "enabled": item.enabled,
                    "visible": item.visible,
                    "destructive": item.destructive,
                    "permission": item.permission,
                }
                for item in sorted(actions, key=lambda item: item.action_id)
            ],
        }


class GenerationGate:
    """Rejects late results after a newer request supersedes an earlier one."""

    def __init__(self) -> None:
        self._generation = 0
        self._lock = RLock()

    @property
    def generation(self) -> int:
        with self._lock:
            return self._generation

    def next(self) -> int:
        with self._lock:
            self._generation += 1
            return self._generation

    def is_current(self, generation: int) -> bool:
        with self._lock:
            return int(generation) == self._generation

    def invalidate(self) -> int:
        return self.next()


class DebouncedInvoker(QObject):
    """Coalesce rapid text/filter changes into one callback on the GUI thread."""

    fired = Signal(object)

    def __init__(
        self, callback: Callable[[Any], Any], delay_ms: int = 250, parent=None
    ) -> None:
        super().__init__(parent)
        if not callable(callback):
            raise TypeError("callback must be callable")
        self._callback = callback
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._invoke)
        self._value: Any = None
        self._delay = max(0, int(delay_ms))
        self.fired.connect(self._callback)

    @property
    def pending(self) -> bool:
        return self._timer.isActive()

    def submit(self, value: Any, *, delay_ms: int | None = None) -> None:
        self._value = value
        self._timer.start(self._delay if delay_ms is None else max(0, int(delay_ms)))

    def flush(self) -> None:
        if not self._timer.isActive():
            return
        self._timer.stop()
        self._invoke()

    def cancel(self) -> None:
        self._timer.stop()
        self._value = None

    @Slot()
    def _invoke(self) -> None:
        value, self._value = self._value, None
        self.fired.emit(value)


@dataclass(slots=True)
class TaskProgress:
    task_id: str
    label: str
    phase: ActionPhase = ActionPhase.QUEUED
    current: int = 0
    total: int = 0
    message: str = ""
    created_at: str = field(default_factory=_utc_now)
    updated_at: str = field(default_factory=_utc_now)

    @property
    def percent(self) -> int | None:
        if self.total <= 0:
            return None
        return max(0, min(100, int(self.current * 100 / self.total)))

    def update(self, current: int, total: int, message: str = "") -> None:
        self.current = max(0, int(current))
        self.total = max(0, int(total))
        self.message = str(message or "")
        self.updated_at = _utc_now()


class OperationLedger:
    """Bounded, thread-safe history for visible long-running UI operations."""

    def __init__(self, max_items: int = 100) -> None:
        self._max_items = max(1, int(max_items))
        self._items: dict[str, TaskProgress] = {}
        self._order: list[str] = []
        self._lock = RLock()

    def add(self, item: TaskProgress) -> None:
        with self._lock:
            if item.task_id in self._items:
                raise ValueError("duplicate task id")
            self._items[item.task_id] = replace(item)
            self._order.append(item.task_id)
            self._trim()

    def update(
        self, task_id: str, *, phase: ActionPhase | None = None,
        current: int | None = None, total: int | None = None, message: str | None = None,
    ) -> TaskProgress:
        with self._lock:
            item = self._items[str(task_id)]
            if phase is not None:
                item.phase = ActionPhase(phase)
            if current is not None or total is not None:
                item.update(
                    item.current if current is None else current,
                    item.total if total is None else total,
                    item.message if message is None else message,
                )
            elif message is not None:
                item.message = str(message)
                item.updated_at = _utc_now()
            return replace(item)

    def remove(self, task_id: str) -> bool:
        with self._lock:
            key = str(task_id)
            removed = self._items.pop(key, None)
            if removed is None:
                return False
            self._order.remove(key)
            return True

    def get(self, task_id: str) -> TaskProgress | None:
        with self._lock:
            item = self._items.get(str(task_id))
            return replace(item) if item else None

    def list(self, *, include_terminal: bool = True) -> list[TaskProgress]:
        with self._lock:
            items = [replace(self._items[key]) for key in self._order if key in self._items]
        if not include_terminal:
            items = [item for item in items if item.phase not in _TERMINAL_PHASES]
        return items

    def clear_terminal(self) -> int:
        with self._lock:
            keys = [key for key in self._order if self._items[key].phase in _TERMINAL_PHASES]
            for key in keys:
                self._items.pop(key, None)
                self._order.remove(key)
            return len(keys)

    def _trim(self) -> None:
        while len(self._order) > self._max_items:
            key = self._order[0]
            if self._items[key].phase not in _TERMINAL_PHASES:
                # Keep active tasks; evict the oldest terminal entry instead.
                candidate = next(
                    (item for item in self._order
                     if self._items[item].phase in _TERMINAL_PHASES),
                    None,
                )
                if candidate is None:
                    return
                key = candidate
            self._order.remove(key)
            self._items.pop(key, None)


class _WorkerSignals(QObject):
    started = Signal(str)
    progress = Signal(str, int, int, str)
    succeeded = Signal(str, object)
    failed = Signal(str, str, str)
    cancelled = Signal(str, str)


class _TaskRunnable(QRunnable):
    def __init__(
        self, task_id: str, callback: Callable[..., Any], args: tuple,
        kwargs: dict, token: CancellationToken, signals: _WorkerSignals,
    ) -> None:
        super().__init__()
        self.task_id = task_id
        self.callback = callback
        self.args = args
        self.kwargs = kwargs
        self.token = token
        self.signals = signals
        self.setAutoDelete(True)

    def run(self) -> None:
        self.signals.started.emit(self.task_id)
        try:
            self.token.raise_if_cancelled()
            value = self.callback(
                *self.args, cancellation=self.token,
                progress=lambda current, total, message="": self.signals.progress.emit(
                    self.task_id, int(current), int(total), str(message)
                ),
                **self.kwargs,
            )
            self.token.raise_if_cancelled()
            self.signals.succeeded.emit(self.task_id, value)
        except TaskCancelled as error:
            self.signals.cancelled.emit(self.task_id, str(error))
        except Exception as error:
            self.signals.failed.emit(
                self.task_id, type(error).__name__, str(error)
            )


@dataclass(slots=True)
class TaskHandle:
    task_id: str
    token: CancellationToken
    created_at: str = field(default_factory=_utc_now)

    def cancel(self, reason: str = "cancelled") -> bool:
        return self.token.cancel(reason)


class UiTaskRunner(QObject):
    """Run explicitly background-safe work and report all lifecycle events."""

    task_started = Signal(str)
    task_progress = Signal(str, int, int, str)
    task_succeeded = Signal(str, object)
    task_failed = Signal(str, str, str)
    task_cancelled = Signal(str, str)

    def __init__(
        self, parent=None, *, pool: QThreadPool | None = None,
        max_concurrent: int | None = None,
    ) -> None:
        super().__init__(parent)
        self._pool = pool or QThreadPool.globalInstance()
        self._max_concurrent = max_concurrent
        self._signals = _WorkerSignals(self)
        self._signals.started.connect(self.task_started)
        self._signals.progress.connect(self.task_progress)
        self._signals.succeeded.connect(self._finish_success)
        self._signals.failed.connect(self._finish_failure)
        self._signals.cancelled.connect(self._finish_cancelled)
        self._handles: dict[str, TaskHandle] = {}
        self._lock = RLock()

    def submit(
        self, callback: Callable[..., Any], *args: Any,
        task_id: str | None = None, **kwargs: Any,
    ) -> TaskHandle:
        if not callable(callback):
            raise TypeError("background callback must be callable")
        reserved = {"cancellation", "progress"}.intersection(kwargs)
        if reserved:
            raise ValueError("reserved background callback arguments: " + ", ".join(sorted(reserved)))
        key = _clean_identifier(task_id or uuid4().hex)
        with self._lock:
            if key in self._handles:
                raise ValueError(f"task already exists: {key}")
            if self._max_concurrent is not None:
                active = len(self._handles)
                if active >= max(1, int(self._max_concurrent)):
                    raise InteractionError("maximum concurrent tasks reached")
            token = CancellationToken()
            handle = TaskHandle(key, token)
            self._handles[key] = handle
        runnable = _TaskRunnable(key, callback, args, dict(kwargs), token, self._signals)
        try:
            self._pool.start(runnable)
        except Exception:
            self._forget(key)
            raise
        return handle

    def cancel(self, task_id: str, reason: str = "cancelled") -> bool:
        with self._lock:
            handle = self._handles.get(str(task_id))
        return handle.cancel(reason) if handle else False

    def cancel_all(self, reason: str = "application shutdown") -> int:
        with self._lock:
            handles = tuple(self._handles.values())
        return sum(1 for item in handles if item.cancel(reason))

    def active_ids(self) -> tuple[str, ...]:
        with self._lock:
            return tuple(self._handles)

    @Slot(str, object)
    def _finish_success(self, task_id: str, value: Any) -> None:
        self._forget(task_id)
        self.task_succeeded.emit(task_id, value)

    @Slot(str, str, str)
    def _finish_failure(self, task_id: str, error_type: str, message: str) -> None:
        self._forget(task_id)
        self.task_failed.emit(task_id, error_type, message)

    @Slot(str, str)
    def _finish_cancelled(self, task_id: str, reason: str) -> None:
        self._forget(task_id)
        self.task_cancelled.emit(task_id, reason)

    def _forget(self, task_id: str) -> None:
        with self._lock:
            self._handles.pop(str(task_id), None)


class ActionDispatcher(QObject):
    """Execute UI-owned callbacks on the GUI event loop after policy checks."""

    action_finished = Signal(str, object)
    action_blocked = Signal(str, str)
    action_failed = Signal(str, str, str)

    def __init__(
        self, registry: ActionRegistry, parent=None, *,
        permission_check: Callable[[ActionSpec], bool] | None = None,
        confirmation: Callable[[ActionSpec], bool] | None = None,
    ) -> None:
        super().__init__(parent)
        self.registry = registry
        self.permission_check = permission_check or (lambda _spec: True)
        self.confirmation = confirmation or (lambda _spec: True)
        self._active: set[str] = set()
        self._lock = RLock()

    def dispatch(self, action_id: str, *args: Any, **kwargs: Any) -> str:
        execution_id = uuid4().hex
        key = _clean_identifier(action_id)
        try:
            spec = self.registry.get(key)
        except UnknownActionError:
            with self._lock:
                if key in self._active:
                    self.action_blocked.emit(key, "الإجراء قيد التنفيذ بالفعل")
                    return execution_id
            raise
        if not spec.enabled:
            self.action_blocked.emit(spec.action_id, "الإجراء غير متاح حاليًا")
            return execution_id
        with self._lock:
            if spec.action_id in self._active and not spec.allow_concurrent:
                self.action_blocked.emit(spec.action_id, "الإجراء قيد التنفيذ بالفعل")
                return execution_id
            self._active.add(spec.action_id)
        try:
            if not self.permission_check(spec):
                self.action_blocked.emit(spec.action_id, "لا توجد صلاحية كافية")
                return execution_id
            if (spec.destructive or spec.confirmation) and not self.confirmation(spec):
                self.action_blocked.emit(spec.action_id, "تم إلغاء التأكيد")
                return execution_id
            result = spec.callback(*args, **kwargs)
            self.action_finished.emit(spec.action_id, result)
        except Exception as error:
            self.action_failed.emit(spec.action_id, type(error).__name__, str(error))
        finally:
            with self._lock:
                self._active.discard(spec.action_id)
        return execution_id


__all__ = [
    "ActionDispatcher", "ActionEvent", "ActionExecution", "ActionOutcome",
    "ActionPhase", "ActionRegistry", "ActionSpec", "CancellationToken",
    "DebouncedInvoker", "DuplicateActionError", "GenerationGate",
    "InteractionError", "InvalidTransitionError", "OperationLedger",
    "TaskCancelled", "TaskHandle", "TaskProgress", "UiTaskRunner",
    "UnknownActionError",
]
