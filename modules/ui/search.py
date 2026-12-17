"""Provider-neutral search orchestration and reusable desktop search results UI."""
from __future__ import annotations

from dataclasses import dataclass, field
from threading import RLock
from types import MappingProxyType
from typing import Any, Callable, Iterable, Mapping
import math
from uuid import uuid4

from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QScrollArea, QStackedWidget, QVBoxLayout, QWidget

from .command_palette import normalize_query
from .controls import EmptyState, ErrorState, ListRow, LoadingState, SearchField, StatusBadge
from .interaction_core import CancellationToken, GenerationGate, TaskCancelled, UiTaskRunner


class SearchError(RuntimeError):
    """Base error for shared search operations."""


class SearchProviderError(SearchError):
    """Raised when a search provider fails."""


@dataclass(frozen=True, slots=True)
class SearchQuery:
    text: str
    scope: str = "all"
    filters: Mapping[str, Any] = field(default_factory=dict, compare=False)
    sort_by: str = "relevance"
    descending: bool = True
    limit: int = 50
    offset: int = 0
    private: bool = False

    def __post_init__(self) -> None:
        text = str(self.text or "").strip()
        if len(text) > 2000:
            raise ValueError("search query is too long")
        if not str(self.scope or "").strip():
            raise ValueError("search scope is required")
        if self.sort_by not in {"relevance", "title", "source"}:
            raise ValueError("unsupported search sort")
        object.__setattr__(self, "text", text)
        object.__setattr__(self, "scope", str(self.scope).strip())
        object.__setattr__(self, "filters", MappingProxyType(dict(self.filters or {})))
        object.__setattr__(self, "limit", max(1, min(500, int(self.limit))))
        object.__setattr__(self, "offset", max(0, int(self.offset)))

    @property
    def normalized(self) -> str:
        return normalize_query(self.text)

    @property
    def terms(self) -> tuple[str, ...]:
        return tuple(self.normalized.split())


@dataclass(frozen=True, slots=True)
class SearchResult:
    result_id: str
    title: str
    snippet: str = ""
    source: str = ""
    kind: str = "item"
    score: float = 0.0
    url: str = ""
    created_at: str = ""
    metadata: Mapping[str, Any] = field(default_factory=dict, compare=False)

    def __post_init__(self) -> None:
        identity = str(self.result_id or "").strip()
        title = str(self.title or "").strip()
        if not identity or not title:
            raise ValueError("search result requires id and title")
        object.__setattr__(self, "result_id", identity)
        object.__setattr__(self, "title", title)
        object.__setattr__(self, "snippet", str(self.snippet or ""))
        object.__setattr__(self, "source", str(self.source or ""))
        object.__setattr__(self, "kind", str(self.kind or "item"))
        score = float(self.score)
        if not math.isfinite(score):
            raise ValueError("search result score must be finite")
        object.__setattr__(self, "score", score)
        object.__setattr__(self, "url", str(self.url or ""))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata or {})))

    @property
    def dedupe_key(self) -> str:
        return self.url.casefold() if self.url else f"{self.source.casefold()}:{self.kind.casefold()}:{self.result_id}"


@dataclass(frozen=True, slots=True)
class SearchProviderSpec:
    provider_id: str
    title: str
    callback: Callable[..., Iterable[SearchResult]] = field(compare=False, repr=False)
    scopes: tuple[str, ...] = ("all",)
    priority: int = 100
    enabled: bool = True
    description: str = ""

    def __post_init__(self) -> None:
        key = str(self.provider_id or "").strip()
        if not key or not str(self.title or "").strip():
            raise ValueError("search provider id and title are required")
        if not callable(self.callback):
            raise TypeError("search provider callback must be callable")
        object.__setattr__(self, "provider_id", key)
        object.__setattr__(self, "title", str(self.title).strip())
        object.__setattr__(self, "scopes", tuple(str(x) for x in self.scopes))


@dataclass(frozen=True, slots=True)
class SearchProviderFailure:
    provider_id: str
    error_type: str
    message: str


@dataclass(frozen=True, slots=True)
class SearchBatch:
    query: SearchQuery
    results: tuple[SearchResult, ...]
    failures: tuple[SearchProviderFailure, ...] = ()
    provider_counts: Mapping[str, int] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "provider_counts", MappingProxyType(dict(self.provider_counts or {})))


class SearchProviderRegistry:
    """Thread-safe catalog of injected search providers."""

    def __init__(self) -> None:
        self._providers: dict[str, SearchProviderSpec] = {}
        self._revision = 0
        self._lock = RLock()

    @property
    def revision(self) -> int:
        with self._lock:
            return self._revision

    def register(self, provider: SearchProviderSpec, *, replace_existing: bool = False) -> None:
        if not isinstance(provider, SearchProviderSpec):
            raise TypeError("register expects SearchProviderSpec")
        with self._lock:
            if provider.provider_id in self._providers and not replace_existing:
                raise ValueError("search provider already registered")
            self._providers[provider.provider_id] = provider
            self._revision += 1

    def unregister(self, provider_id: str) -> bool:
        with self._lock:
            removed = self._providers.pop(str(provider_id), None)
            if removed is not None:
                self._revision += 1
            return removed is not None

    def get(self, provider_id: str) -> SearchProviderSpec:
        with self._lock:
            try:
                return self._providers[str(provider_id)]
            except KeyError as error:
                raise KeyError(f"unknown search provider: {provider_id}") from error

    def list(self, scope: str = "all") -> tuple[SearchProviderSpec, ...]:
        with self._lock:
            providers = tuple(self._providers.values())
        return tuple(sorted(
            (
                item for item in providers
                if item.enabled and ("all" in item.scopes or scope in item.scopes)
            ),
            key=lambda item: (item.priority, item.provider_id),
        ))

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            providers = tuple(self._providers.values())
            revision = self._revision
        return {
            "revision": revision,
            "providers": [
                {
                    "provider_id": item.provider_id,
                    "title": item.title,
                    "scopes": list(item.scopes),
                    "priority": item.priority,
                    "enabled": item.enabled,
                }
                for item in sorted(providers, key=lambda item: item.provider_id)
            ],
        }


class SearchHistory:
    """Bounded, deduplicated local history; private queries are never recorded."""

    def __init__(self, max_items: int = 30) -> None:
        self._max_items = max(1, int(max_items))
        self._items: list[str] = []

    def add(self, query: SearchQuery | str) -> bool:
        if isinstance(query, SearchQuery):
            if query.private:
                return False
            value = query.text.strip()
        else:
            value = str(query or "").strip()
        if not value:
            return False
        folded = normalize_query(value)
        self._items = [item for item in self._items if normalize_query(item) != folded]
        self._items.insert(0, value)
        del self._items[self._max_items:]
        return True

    def list(self, query: str = "") -> tuple[str, ...]:
        needle = normalize_query(query)
        if not needle:
            return tuple(self._items)
        return tuple(item for item in self._items if needle in normalize_query(item))

    def remove(self, query: str) -> bool:
        folded = normalize_query(query)
        before = len(self._items)
        self._items = [item for item in self._items if normalize_query(item) != folded]
        return len(self._items) != before

    def clear(self) -> None:
        self._items.clear()

    def snapshot(self) -> dict[str, Any]:
        return {"count": len(self._items), "queries": list(self._items)}


class SearchEngine:
    """Executes providers, isolates failures, deduplicates and ranks results."""

    def __init__(self, providers: SearchProviderRegistry) -> None:
        self.providers = providers

    def search(
        self, query: SearchQuery, *,
        cancellation: CancellationToken,
        progress: Callable[[int, int, str], Any] | None = None,
    ) -> SearchBatch:
        if not isinstance(query, SearchQuery):
            raise TypeError("search expects SearchQuery")
        providers = self.providers.list(query.scope)
        failures: list[SearchProviderFailure] = []
        counts: dict[str, int] = {}
        unique: dict[str, SearchResult] = {}
        for index, provider in enumerate(providers, 1):
            cancellation.raise_if_cancelled()
            if progress:
                progress(index - 1, len(providers), provider.title)
            try:
                rows = provider.callback(
                    query, cancellation=cancellation,
                    progress=lambda current, total, message="": progress(
                        current, total, f"{provider.title}: {message}"
                    ) if progress else None,
                )
                if rows is None:
                    rows = ()
                elif isinstance(rows, (str, bytes, Mapping)) or not isinstance(rows, Iterable):
                    raise TypeError("search providers must return an iterable of SearchResult items")
                count = 0
                for row in rows or ():
                    cancellation.raise_if_cancelled()
                    if not isinstance(row, SearchResult):
                        raise TypeError("search providers must return SearchResult items")
                    count += 1
                    previous = unique.get(row.dedupe_key)
                    if previous is None or row.score > previous.score:
                        unique[row.dedupe_key] = row
                counts[provider.provider_id] = count
            except (TaskCancelled, TypeError):
                raise
            except Exception as error:
                failures.append(SearchProviderFailure(
                    provider.provider_id, type(error).__name__, str(error),
                ))
            if progress:
                progress(index, len(providers), provider.title)
        results = list(unique.values())
        if query.sort_by == "title":
            results.sort(key=lambda item: item.title.casefold(), reverse=query.descending)
        elif query.sort_by == "source":
            results.sort(key=lambda item: item.source.casefold(), reverse=query.descending)
        else:
            results.sort(key=lambda item: item.score, reverse=query.descending)
        return SearchBatch(
            query,
            tuple(results[query.offset:query.offset + query.limit]),
            tuple(failures),
            counts,
        )


class SearchController(QObject):
    """Asynchronous search controller with generation-based stale-result rejection."""

    started = Signal(object)
    progress_changed = Signal(int, int, str)
    results_ready = Signal(object)
    failed = Signal(str, str)
    cancelled = Signal()
    cleared = Signal()

    def __init__(
        self, engine: SearchEngine, parent=None, *,
        runner: UiTaskRunner | None = None,
        history: SearchHistory | None = None,
    ) -> None:
        super().__init__(parent)
        self.engine = engine
        self.runner = runner or UiTaskRunner(self, max_concurrent=2)
        self.history = history or SearchHistory()
        self._gate = GenerationGate()
        self._active_task = ""
        self._tasks: dict[str, tuple[int, SearchQuery]] = {}
        self._last_query: SearchQuery | None = None
        self.runner.task_progress.connect(self._on_progress)
        self.runner.task_succeeded.connect(self._on_success)
        self.runner.task_failed.connect(self._on_failure)
        self.runner.task_cancelled.connect(self._on_cancelled)

    def search(self, query: SearchQuery | str, **options: Any) -> int:
        item = query if isinstance(query, SearchQuery) else SearchQuery(str(query), **options)
        if not item.text:
            self.clear()
            return self._gate.generation
        if self._active_task:
            self.runner.cancel(self._active_task, "superseded by newer search")
        generation = self._gate.next()
        task_id = f"search:{generation}:{uuid4().hex[:8]}"
        self._active_task = task_id
        self._last_query = item
        self.history.add(item)
        self._tasks[task_id] = (generation, item)
        self.started.emit(item)
        try:
            self.runner.submit(self.engine.search, item, task_id=task_id)
        except Exception as error:
            self._tasks.pop(task_id, None)
            self._active_task = ""
            self.failed.emit(type(error).__name__, str(error))
            raise
        return generation

    def retry(self) -> int | None:
        if self._last_query is None:
            return None
        return self.search(self._last_query)

    def cancel(self) -> bool:
        if not self._active_task:
            return False
        self._gate.invalidate()
        task_id, self._active_task = self._active_task, ""
        cancelled = self.runner.cancel(task_id, "search cancelled")
        if cancelled:
            self.cancelled.emit()
        return cancelled

    def clear(self) -> None:
        if self._active_task:
            self.runner.cancel(self._active_task, "search cleared")
        self._active_task = ""
        self._gate.invalidate()
        self._last_query = None
        self.cleared.emit()

    def _on_progress(self, task_id: str, current: int, total: int, message: str) -> None:
        identity = self._tasks.get(str(task_id))
        if identity and self._gate.is_current(identity[0]):
            self.progress_changed.emit(current, total, message)

    def _on_success(self, task_id: str, value: Any) -> None:
        identity = self._tasks.pop(str(task_id), None)
        if identity is None:
            return
        generation, _query = identity
        if self._gate.is_current(generation):
            self._active_task = ""
            if isinstance(value, SearchBatch) and value.failures and not value.results:
                summary = "; ".join(
                    f"{item.provider_id}: {item.message}" for item in value.failures
                )
                self.failed.emit("SearchProviderError", summary)
            else:
                self.results_ready.emit(value)

    def _on_failure(self, task_id: str, error_type: str, message: str) -> None:
        identity = self._tasks.pop(str(task_id), None)
        if identity is None:
            return
        generation, _query = identity
        if self._gate.is_current(generation):
            self._active_task = ""
            self.failed.emit(error_type, message)

    def _on_cancelled(self, task_id: str, _reason: str) -> None:
        identity = self._tasks.pop(str(task_id), None)
        if identity is None:
            return
        generation, _query = identity
        if self._gate.is_current(generation):
            self._active_task = ""
            self.cancelled.emit()


class SearchResultRow(ListRow):
    """Search result row with source and result type metadata."""

    def __init__(self, result: SearchResult, parent: QWidget | None = None) -> None:
        subtitle = result.snippet
        if result.source:
            subtitle = " — ".join(item for item in (subtitle, result.source) if item)
        super().__init__(result.title, subtitle, parent)
        self.result = result
        self.setProperty("resultKind", result.kind)
        self.setAccessibleDescription(" — ".join(
            item for item in (result.title, result.snippet, result.source) if item
        ))


class SearchResultsWidget(QWidget):
    """Search box and results list with loading, empty and error states."""

    result_activated = Signal(object)
    search_submitted = Signal(str)
    retry_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("veioSearchResults")
        self._bound_controller: SearchController | None = None
        self.search = SearchField(
            "ابحث في VEIO…", self, delay_ms=180,
            accessible_name="البحث في VEIO",
        )
        self.search.submitted.connect(self.search_submitted)
        self.loading = LoadingState("جارٍ البحث…", self)
        self.empty = EmptyState("لا توجد نتائج", "جرّب كلمات بحث مختلفة", self)
        self.error = ErrorState("تعذر إكمال البحث", "حدث خطأ أثناء البحث", self)
        self.error.retry_requested.connect(self.retry_requested)
        self.list_host = QWidget(self)
        self.list_layout = QVBoxLayout(self.list_host)
        self.list_layout.setContentsMargins(0, 0, 0, 0)
        self.list_layout.setSpacing(6)
        self.scroll = QScrollArea(self)
        self.scroll.setWidgetResizable(True)
        self.scroll.setWidget(self.list_host)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.count_badge = StatusBadge("0 نتيجة", self)
        self.stack = QStackedWidget(self)
        self.stack.addWidget(self.loading)
        self.stack.addWidget(self.empty)
        self.stack.addWidget(self.error)
        self.stack.addWidget(self.scroll)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        header = QHBoxLayout()
        header.addWidget(self.search, 1)
        header.addWidget(self.count_badge)
        layout.addLayout(header)
        layout.addWidget(self.stack, 1)
        self.set_empty()

    def bind_controller(self, controller: SearchController) -> None:
        if self._bound_controller is not None:
            if self._bound_controller is controller:
                return
            raise RuntimeError("search results widget is already bound to a controller")
        self._bound_controller = controller
        self.search_submitted.connect(lambda text: controller.search(text))
        self.retry_requested.connect(controller.retry)
        controller.started.connect(lambda _query: self.set_loading())
        controller.progress_changed.connect(self._set_progress)
        controller.results_ready.connect(self.set_batch)
        controller.failed.connect(lambda kind, message: self.set_error(f"{kind}: {message}"))
        controller.cleared.connect(self.set_empty)

    def set_loading(self) -> None:
        self.stack.setCurrentWidget(self.loading)

    def set_empty(self) -> None:
        self.count_badge.setText("0 نتيجة")
        self.stack.setCurrentWidget(self.empty)

    def set_error(self, message: str) -> None:
        self.error.set_error(message)
        self.stack.setCurrentWidget(self.error)

    def set_batch(self, batch: SearchBatch) -> None:
        results = batch.results if isinstance(batch, SearchBatch) else tuple(batch or ())
        while self.list_layout.count():
            item = self.list_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        for result in results:
            row = SearchResultRow(result, self.list_host)
            row.activated.connect(lambda item=result: self.result_activated.emit(item))
            self.list_layout.addWidget(row)
        self.list_layout.addStretch(1)
        self.count_badge.setText(f"{len(results)} نتيجة")
        self.stack.setCurrentWidget(self.scroll if results else self.empty)

    def _set_progress(self, current: int, total: int, message: str) -> None:
        self.loading.set_progress(current, total, message)


__all__ = [
    "SearchBatch", "SearchController", "SearchEngine", "SearchError",
    "SearchHistory", "SearchProviderError", "SearchProviderFailure",
    "SearchProviderRegistry", "SearchProviderSpec", "SearchQuery",
    "SearchResult", "SearchResultRow", "SearchResultsWidget",
]
