"""Page loading lifecycle, stale-result protection and reusable page states."""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from enum import Enum
from threading import RLock
from typing import Any, Callable, Mapping
from uuid import uuid4
from weakref import ref as weakref_ref

from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QFrame, QStackedWidget, QVBoxLayout, QWidget

from .accessibility import AccessibilityContract, apply_accessibility_contract
from .controls import EmptyState, ErrorState, LoadingState
from .interaction_core import UiTaskRunner


class PagePhase(str, Enum):
    IDLE = "idle"
    LOADING = "loading"
    READY = "ready"
    EMPTY = "empty"
    ERROR = "error"
    CANCELLED = "cancelled"


@dataclass(frozen=True, slots=True)
class PageSnapshot:
    page_id: str
    phase: PagePhase
    generation: int
    message: str = ""
    error_type: str = ""
    progress_current: int = 0
    progress_total: int = 0
    created_at: str = ""
    updated_at: str = ""
    finished_at: str = ""

    @property
    def progress_percent(self) -> int | None:
        if self.progress_total <= 0:
            return None
        return max(0, min(100, int(self.progress_current * 100 / self.progress_total)))


@dataclass(frozen=True, slots=True)
class PageStateEvent:
    page_id: str
    snapshot: PageSnapshot


class PageStateStore:
    """Thread-safe page-state store with generation checks against late results."""

    def __init__(self) -> None:
        self._states: dict[str, PageSnapshot] = {}
        self._listeners: dict[str, Callable[[PageStateEvent], Any]] = {}
        self._lock = RLock()

    def subscribe(self, callback: Callable[[PageStateEvent], Any]) -> str:
        if not callable(callback):
            raise TypeError("page state listener must be callable")
        key = uuid4().hex
        with self._lock:
            self._listeners[key] = callback
        return key

    def unsubscribe(self, token: str) -> bool:
        with self._lock:
            return self._listeners.pop(str(token), None) is not None

    def get(self, page_id: str) -> PageSnapshot:
        key = self._validate_id(page_id)
        with self._lock:
            return self._states.get(key) or self._initial(key)

    def begin(self, page_id: str, message: str = "جارٍ تحميل الصفحة…") -> PageSnapshot:
        key = self._validate_id(page_id)
        with self._lock:
            previous = self._states.get(key)
            generation = (previous.generation + 1) if previous else 1
            now = self._now()
            snapshot = PageSnapshot(
                key, PagePhase.LOADING, generation, str(message),
                created_at=now, updated_at=now,
            )
            self._states[key] = snapshot
            event = PageStateEvent(key, snapshot)
        self._publish(event)
        return snapshot

    def progress(
        self, page_id: str, generation: int, current: int, total: int,
        message: str = "",
    ) -> PageSnapshot | None:
        return self._update(
            page_id, generation, phase=PagePhase.LOADING,
            progress_current=max(0, int(current)),
            progress_total=max(0, int(total)),
            message=str(message or ""),
        )

    def ready(self, page_id: str, generation: int, message: str = "") -> PageSnapshot | None:
        return self._finish(page_id, generation, PagePhase.READY, message)

    def empty(self, page_id: str, generation: int, message: str = "لا توجد نتائج") -> PageSnapshot | None:
        return self._finish(page_id, generation, PagePhase.EMPTY, message)

    def error(
        self, page_id: str, generation: int, error_type: str,
        message: str,
    ) -> PageSnapshot | None:
        return self._finish(
            page_id, generation, PagePhase.ERROR, message,
            error_type=str(error_type or "Error"),
        )

    def cancelled(self, page_id: str, generation: int, message: str = "تم إلغاء التحميل") -> PageSnapshot | None:
        return self._finish(page_id, generation, PagePhase.CANCELLED, message)

    def reset(self, page_id: str) -> PageSnapshot:
        key = self._validate_id(page_id)
        with self._lock:
            previous = self._states.get(key)
            generation = previous.generation + 1 if previous else 1
            now = self._now()
            snapshot = PageSnapshot(
                key, PagePhase.IDLE, generation,
                created_at=now, updated_at=now,
            )
            self._states[key] = snapshot
            event = PageStateEvent(key, snapshot)
        self._publish(event)
        return snapshot

    def snapshot(self) -> dict[str, dict[str, Any]]:
        with self._lock:
            items = tuple(self._states.values())
        return {
            item.page_id: {
                "phase": item.phase.value,
                "generation": item.generation,
                "message": item.message,
                "error_type": item.error_type,
                "progress_current": item.progress_current,
                "progress_total": item.progress_total,
                "progress_percent": item.progress_percent,
                "updated_at": item.updated_at,
            }
            for item in items
        }

    def _update(self, page_id: str, generation: int, **changes: Any) -> PageSnapshot | None:
        key = self._validate_id(page_id)
        with self._lock:
            current = self._states.get(key)
            if current is None or current.generation != int(generation) or current.phase is not PagePhase.LOADING:
                return None
            snapshot = replace(current, updated_at=self._now(), **changes)
            self._states[key] = snapshot
            event = PageStateEvent(key, snapshot)
        self._publish(event)
        return snapshot

    def _finish(
        self, page_id: str, generation: int, phase: PagePhase,
        message: str, *, error_type: str = "",
    ) -> PageSnapshot | None:
        key = self._validate_id(page_id)
        with self._lock:
            current = self._states.get(key)
            if current is None or current.generation != int(generation) or current.phase is not PagePhase.LOADING:
                return None
            now = self._now()
            snapshot = replace(
                current, phase=phase, message=str(message or ""),
                error_type=error_type, updated_at=now, finished_at=now,
            )
            self._states[key] = snapshot
            event = PageStateEvent(key, snapshot)
        self._publish(event)
        return snapshot

    def _publish(self, event: PageStateEvent) -> None:
        with self._lock:
            listeners = tuple(self._listeners.values())
        for callback in listeners:
            try:
                callback(event)
            except Exception:
                continue

    @staticmethod
    def _validate_id(page_id: str) -> str:
        key = str(page_id or "").strip()
        if not key or len(key) > 120 or any(ord(char) < 32 for char in key):
            raise ValueError("page id must contain 1..120 printable characters")
        return key

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat(timespec="milliseconds")

    @classmethod
    def _initial(cls, page_id: str) -> PageSnapshot:
        now = cls._now()
        return PageSnapshot(page_id, PagePhase.IDLE, 0, created_at=now, updated_at=now)


@dataclass(slots=True)
class _LoadRequest:
    page_id: str
    generation: int
    callback: Callable[..., Any]
    args: tuple[Any, ...]
    kwargs: dict[str, Any]
    empty_check: Callable[[Any], bool]


class PageLoadController(QObject):
    """Runs background page loaders and ignores results from superseded requests."""

    loading = Signal(str, object)
    progress_changed = Signal(str, object)
    ready = Signal(str, object)
    empty = Signal(str, object)
    failed = Signal(str, str, str)
    cancelled = Signal(str)

    def __init__(
        self, store: PageStateStore | None = None, parent=None, *,
        runner: UiTaskRunner | None = None,
    ) -> None:
        super().__init__(parent)
        self.store = store or PageStateStore()
        self.runner = runner or UiTaskRunner(self, max_concurrent=8)
        self._requests: dict[str, _LoadRequest] = {}
        self._last_requests: dict[str, _LoadRequest] = {}
        self._task_to_page: dict[str, tuple[str, int]] = {}
        self.runner.task_started.connect(self._on_started)
        self.runner.task_progress.connect(self._on_progress)
        self.runner.task_succeeded.connect(self._on_success)
        self.runner.task_failed.connect(self._on_failure)
        self.runner.task_cancelled.connect(self._on_cancelled)

    def load(
        self, page_id: str, callback: Callable[..., Any], *args: Any,
        message: str = "جارٍ تحميل الصفحة…",
        empty_check: Callable[[Any], bool] | None = None,
        **kwargs: Any,
    ) -> int:
        key = PageStateStore._validate_id(page_id)
        if not callable(callback):
            raise TypeError("page loader must be callable")
        previous = self._requests.get(key)
        if previous is not None:
            old_task = self._task_id(key, previous.generation)
            self.runner.cancel(old_task, "superseded by a newer page request")
        snapshot = self.store.begin(key, message)
        request = _LoadRequest(
            key, snapshot.generation, callback, args, dict(kwargs),
            empty_check or (
                lambda value: value is None
                or (isinstance(value, (str, list, tuple, set, dict)) and len(value) == 0)
            ),
        )
        self._requests[key] = request
        self._last_requests[key] = request
        task_id = self._task_id(key, snapshot.generation)
        self._task_to_page[task_id] = (key, snapshot.generation)

        def _work(*, cancellation, progress):
            cancellation.raise_if_cancelled()
            return callback(
                *args, cancellation=cancellation, progress=progress, **kwargs,
            )

        try:
            self.runner.submit(_work, task_id=task_id)
        except Exception as error:
            self._task_to_page.pop(task_id, None)
            self._requests.pop(key, None)
            self.store.error(key, snapshot.generation, type(error).__name__, str(error))
            raise
        return snapshot.generation

    def retry(self, page_id: str) -> int | None:
        request = self._last_requests.get(str(page_id))
        if request is None:
            return None
        return self.load(
            request.page_id, request.callback, *request.args,
            empty_check=request.empty_check, **request.kwargs,
        )

    def cancel(self, page_id: str, reason: str = "user cancelled") -> bool:
        key = str(page_id)
        request = self._requests.get(key)
        if request is None:
            return False
        return self.runner.cancel(self._task_id(key, request.generation), reason)

    def cancel_all(self, reason: str = "page controller stopped") -> int:
        return self.runner.cancel_all(reason)

    def _on_started(self, task_id: str) -> None:
        identity = self._task_to_page.get(str(task_id))
        if identity is None:
            return
        page_id, generation = identity
        snapshot = self.store.get(page_id)
        if snapshot.generation == generation:
            self.loading.emit(page_id, snapshot)

    def _on_progress(self, task_id: str, current: int, total: int, message: str) -> None:
        identity = self._task_to_page.get(str(task_id))
        if identity is None:
            return
        page_id, generation = identity
        snapshot = self.store.progress(page_id, generation, current, total, message)
        if snapshot is not None:
            self.progress_changed.emit(page_id, snapshot)

    def _on_success(self, task_id: str, value: Any) -> None:
        identity = self._task_to_page.pop(str(task_id), None)
        if identity is None:
            return
        page_id, generation = identity
        request = self._requests.get(page_id)
        if request is None or request.generation != generation:
            return
        try:
            is_empty = bool(request.empty_check(value))
        except Exception as error:
            snapshot = self.store.error(page_id, generation, type(error).__name__, str(error))
            if snapshot is not None:
                self.failed.emit(page_id, type(error).__name__, str(error))
            self._requests.pop(page_id, None)
            return
        if is_empty:
            snapshot = self.store.empty(page_id, generation)
            if snapshot is not None:
                self.empty.emit(page_id, value)
        else:
            snapshot = self.store.ready(page_id, generation)
            if snapshot is not None:
                self.ready.emit(page_id, value)
        self._requests.pop(page_id, None)

    def _on_failure(self, task_id: str, error_type: str, message: str) -> None:
        identity = self._task_to_page.pop(str(task_id), None)
        if identity is None:
            return
        page_id, generation = identity
        request = self._requests.get(page_id)
        if request is None or request.generation != generation:
            return
        snapshot = self.store.error(page_id, generation, error_type, message)
        if snapshot is not None:
            self.failed.emit(page_id, error_type, message)
        self._requests.pop(page_id, None)

    def _on_cancelled(self, task_id: str, reason: str) -> None:
        identity = self._task_to_page.pop(str(task_id), None)
        if identity is None:
            return
        page_id, generation = identity
        request = self._requests.get(page_id)
        if request is None or request.generation != generation:
            return
        snapshot = self.store.cancelled(page_id, generation, reason)
        if snapshot is not None:
            self.cancelled.emit(page_id)
        self._requests.pop(page_id, None)

    @staticmethod
    def _task_id(page_id: str, generation: int) -> str:
        return f"page-load:{page_id}:{generation}"


class PageStateWidget(QFrame):
    """Stacked loading/empty/error/content states for a single page."""

    retry_requested = Signal()

    def __init__(self, parent: QWidget | None = None, *, page_title: str = "الصفحة") -> None:
        super().__init__(parent)
        self.setObjectName("veioPageState")
        self.stack = QStackedWidget(self)
        self.loading = LoadingState("جارٍ تحميل الصفحة…", self)
        self.empty = EmptyState("لا توجد نتائج", "لا يوجد محتوى لعرضه حاليًا", self)
        self.error = ErrorState("تعذر تحميل الصفحة", "حدث خطأ أثناء جلب البيانات", self)
        self.error.retry_requested.connect(self.retry_requested)
        self._content: QWidget | None = None
        self.stack.addWidget(self.loading)
        self.stack.addWidget(self.empty)
        self.stack.addWidget(self.error)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.stack)
        apply_accessibility_contract(
            self,
            AccessibilityContract(
                name=page_title, description="حالات تحميل ومحتوى الصفحة",
                role="region",
            ),
        )

    def set_content(self, widget: QWidget) -> None:
        if self._content is not None:
            self.stack.removeWidget(self._content)
            self._content.setParent(None)
        self._content = widget
        self.stack.addWidget(widget)

    def show_snapshot(self, snapshot: PageSnapshot) -> None:
        if snapshot.phase is PagePhase.LOADING:
            self.loading.set_progress(
                snapshot.progress_current, snapshot.progress_total,
                snapshot.message or "جارٍ التحميل…",
            )
            self.stack.setCurrentWidget(self.loading)
        elif snapshot.phase is PagePhase.EMPTY:
            self.empty.set_content("لا توجد نتائج", snapshot.message)
            self.stack.setCurrentWidget(self.empty)
        elif snapshot.phase is PagePhase.ERROR:
            self.error.set_error(snapshot.message, code=snapshot.error_type)
            self.stack.setCurrentWidget(self.error)
        elif snapshot.phase is PagePhase.CANCELLED:
            self.empty.set_content("تم إلغاء التحميل", snapshot.message)
            self.stack.setCurrentWidget(self.empty)
        elif snapshot.phase is PagePhase.READY and self._content is not None:
            self.stack.setCurrentWidget(self._content)
        else:
            self.stack.setCurrentWidget(self.empty)


class PageStatePresenter(QObject):
    """Marshals store events to a page widget and wires retry to a loader."""

    def __init__(
        self, page_id: str, store: PageStateStore, widget: PageStateWidget,
        parent=None, *, controller: PageLoadController | None = None,
    ) -> None:
        super().__init__(parent or widget)
        self.page_id = str(page_id)
        self.store = store
        self.widget = widget
        self.controller = controller
        self._notify_signal = _PagePresenterSignal(self)
        self._notify_signal.changed.connect(self._render)
        self_ref = weakref_ref(self)
        page_key = self.page_id
        def _notify(event: PageStateEvent) -> None:
            presenter = self_ref()
            if presenter is not None and event.page_id == page_key:
                presenter._notify_signal.changed.emit(event)
        self._subscription = store.subscribe(_notify)
        widget.retry_requested.connect(self._retry)
        self._render(PageStateEvent(self.page_id, store.get(self.page_id)))

    def dispose(self) -> None:
        self.store.unsubscribe(self._subscription)

    def _render(self, event: PageStateEvent) -> None:
        if event.page_id == self.page_id:
            self.widget.show_snapshot(event.snapshot)

    def _retry(self) -> None:
        if self.controller is not None:
            self.controller.retry(self.page_id)


class _PagePresenterSignal(QObject):
    changed = Signal(object)


__all__ = [
    "PageLoadController", "PagePhase", "PageSnapshot", "PageStateEvent",
    "PageStatePresenter", "PageStateStore", "PageStateWidget",
]
