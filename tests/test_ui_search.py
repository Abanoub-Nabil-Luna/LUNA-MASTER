"""Offscreen tests for provider-neutral search and result presentation."""
from __future__ import annotations

import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import time

import pytest
from PySide6.QtCore import QEventLoop, QTimer
from PySide6.QtWidgets import QApplication

from modules.ui.interaction_core import CancellationToken
from modules.ui.search import (
    SearchBatch, SearchController, SearchEngine, SearchHistory,
    SearchProviderRegistry, SearchProviderSpec, SearchQuery, SearchResult,
    SearchResultsWidget,
)


@pytest.fixture(scope="module")
def app():
    instance = QApplication.instance() or QApplication([])
    yield instance


def wait_until(predicate, timeout_ms=3000):
    if predicate():
        return
    loop = QEventLoop()
    poll = QTimer()
    poll.setInterval(10)
    poll.timeout.connect(lambda: loop.quit() if predicate() else None)
    poll.start()
    QTimer.singleShot(timeout_ms, loop.quit)
    loop.exec()
    poll.stop()
    assert predicate()


def result(key, title, **kwargs):
    return SearchResult(key, title, **kwargs)


def test_search_query_normalizes_filters_and_limits():
    query = SearchQuery("  مُحادثة  ", filters={"kind": "file"}, limit=900, offset=-2)
    assert query.normalized == "محادثه"
    assert query.terms == ("محادثه",)
    assert query.limit == 500
    assert query.offset == 0
    assert query.filters["kind"] == "file"
    with pytest.raises(ValueError):
        SearchQuery("x", sort_by="random")


def test_search_result_requires_identity_title_and_finite_score():
    with pytest.raises(ValueError):
        SearchResult("", "Title")
    with pytest.raises(ValueError):
        SearchResult("id", " ")
    with pytest.raises(ValueError):
        SearchResult("id", "Title", score=float("nan"))


def test_search_provider_registry_filters_by_scope_and_snapshots_metadata():
    registry = SearchProviderRegistry()
    registry.register(SearchProviderSpec("files", "Files", lambda *_args, **_kwargs: (), scopes=("files",)))
    registry.register(SearchProviderSpec("all", "Everything", lambda *_args, **_kwargs: ()))
    assert [x.provider_id for x in registry.list("files")] == ["all", "files"]
    assert [x.provider_id for x in registry.list("chat")] == ["all"]
    snapshot = registry.snapshot()
    assert snapshot["revision"] == 2
    assert "callback" not in snapshot["providers"][0]


def test_search_provider_registry_rejects_duplicates_and_unregisters():
    registry = SearchProviderRegistry()
    provider = SearchProviderSpec("files", "Files", lambda *_args, **_kwargs: ())
    registry.register(provider)
    with pytest.raises(ValueError):
        registry.register(provider)
    assert registry.unregister("files") is True
    assert registry.unregister("files") is False


def test_search_history_deduplicates_arabic_and_excludes_private_queries():
    history = SearchHistory(max_items=3)
    history.add("مُحادثة")
    history.add("محادثة")
    history.add(SearchQuery("مفتاح سري", private=True))
    history.add("مشاريع")
    assert history.list() == ("مشاريع", "محادثة")
    assert history.remove("مُحادثة") is True
    history.clear()
    assert history.list() == ()


def test_search_engine_deduplicates_and_ranks_results():
    registry = SearchProviderRegistry()
    registry.register(SearchProviderSpec(
        "local", "Local",
        lambda query, *, cancellation, progress: (
            result("1", "Project A", source="local", score=0.6, url="https://example.com/a"),
            result("2", "Project B", source="local", score=0.8),
        ),
    ))
    registry.register(SearchProviderSpec(
        "remote", "Remote",
        lambda query, *, cancellation, progress: (
            result("duplicate", "Project A better", source="remote", score=0.9, url="https://example.com/a"),
        ),
    ))
    batch = SearchEngine(registry).search(SearchQuery("projects"), cancellation=CancellationToken())
    assert len(batch.results) == 2
    assert batch.results[0].title == "Project A better"
    assert batch.provider_counts == {"local": 2, "remote": 1}


def test_search_engine_isolates_provider_failures_and_returns_partial_results():
    registry = SearchProviderRegistry()
    registry.register(SearchProviderSpec(
        "broken", "Broken",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(RuntimeError("offline")),
        priority=1,
    ))
    registry.register(SearchProviderSpec(
        "healthy", "Healthy",
        lambda *_args, **_kwargs: (result("one", "Found"),),
    ))
    batch = SearchEngine(registry).search(SearchQuery("find"), cancellation=CancellationToken())
    assert len(batch.results) == 1
    assert batch.failures[0].provider_id == "broken"


def test_search_engine_rejects_invalid_provider_result_types():
    registry = SearchProviderRegistry()
    registry.register(SearchProviderSpec("bad", "Bad", lambda *_args, **_kwargs: ("text",)))
    with pytest.raises(TypeError):
        SearchEngine(registry).search(SearchQuery("x"), cancellation=CancellationToken())


def test_search_engine_applies_sort_and_pagination():
    registry = SearchProviderRegistry()
    registry.register(SearchProviderSpec(
        "local", "Local",
        lambda *_args, **_kwargs: (
            result("a", "Zebra", score=0.1),
            result("b", "Alpha", score=0.9),
            result("c", "Beta", score=0.5),
        ),
    ))
    batch = SearchEngine(registry).search(
        SearchQuery("x", sort_by="title", descending=False, offset=1, limit=1),
        cancellation=CancellationToken(),
    )
    assert [x.title for x in batch.results] == ["Beta"]


def test_search_controller_emits_async_results_and_records_history(app):
    registry = SearchProviderRegistry()
    registry.register(SearchProviderSpec(
        "local", "Local",
        lambda query, *, cancellation, progress: (result("one", query.text),),
    ))
    controller = SearchController(SearchEngine(registry))
    batches = []
    controller.results_ready.connect(batches.append)
    controller.search("projects")
    wait_until(lambda: bool(batches))
    assert isinstance(batches[0], SearchBatch)
    assert batches[0].results[0].title == "projects"
    assert controller.history.list() == ("projects",)


def test_search_controller_rejects_stale_results_from_previous_query(app):
    registry = SearchProviderRegistry()

    def provider(query, *, cancellation, progress):
        if query.text == "slow":
            time.sleep(0.2)
        return (result(query.text, query.text),)

    registry.register(SearchProviderSpec("local", "Local", provider))
    controller = SearchController(SearchEngine(registry))
    batches = []
    controller.results_ready.connect(batches.append)
    controller.search("slow")
    controller.search("fast")
    wait_until(lambda: bool(batches))
    time.sleep(0.25)
    app.processEvents()
    assert [batch.results[0].title for batch in batches] == ["fast"]


def test_search_controller_handles_clear_cancel_and_retry(app):
    registry = SearchProviderRegistry()
    attempts = []

    def provider(query, *, cancellation, progress):
        attempts.append(query.text)
        if len(attempts) == 1:
            raise RuntimeError("temporary")
        return (result("ok", "Recovered"),)

    registry.register(SearchProviderSpec("local", "Local", provider))
    controller = SearchController(SearchEngine(registry))
    failures, batches = [], []
    controller.failed.connect(lambda *args: failures.append(args))
    controller.results_ready.connect(batches.append)
    controller.search("retry")
    wait_until(lambda: bool(failures))
    controller.retry()
    wait_until(lambda: bool(batches))
    assert attempts == ["retry", "retry"]
    controller.clear()


def test_search_results_widget_renders_results_and_activates_rows(app):
    widget = SearchResultsWidget()
    activated = []
    widget.result_activated.connect(activated.append)
    item = result("project-1", "VEIO", snippet="Desktop workspace", source="Projects")
    widget.set_batch(SearchBatch(SearchQuery("veio"), (item,)))
    assert widget.stack.currentWidget() is widget.scroll
    row = widget.list_layout.itemAt(0).widget()
    row.activated.emit()
    assert activated == [item]
    widget.set_empty()
    assert widget.stack.currentWidget() is widget.empty


def test_search_results_widget_binds_only_one_controller(app):
    registry = SearchProviderRegistry()
    controller = SearchController(SearchEngine(registry))
    widget = SearchResultsWidget()
    widget.bind_controller(controller)
    widget.bind_controller(controller)
    with pytest.raises(RuntimeError):
        widget.bind_controller(SearchController(SearchEngine(registry)))
