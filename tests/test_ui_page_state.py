"""Tests for page-state transitions and background page loading."""
from __future__ import annotations

import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import time

import pytest
from PySide6.QtCore import QEventLoop, QTimer
from PySide6.QtWidgets import QApplication, QLabel, QWidget

from modules.ui.page_state import (
    PageLoadController, PagePhase, PageStatePresenter, PageStateStore,
    PageStateWidget,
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


def test_page_state_store_generations_reject_stale_results():
    store = PageStateStore()
    first = store.begin("projects")
    second = store.begin("projects")
    assert second.generation > first.generation
    assert store.ready("projects", first.generation) is None
    current = store.ready("projects", second.generation, "تم التحميل")
    assert current.phase is PagePhase.READY
    assert current.message == "تم التحميل"


def test_page_state_store_progress_and_terminal_transitions():
    store = PageStateStore()
    loading = store.begin("files")
    progress = store.progress("files", loading.generation, 3, 10, "3 ملفات")
    assert progress.progress_percent == 30
    error = store.error("files", loading.generation, "NetworkError", "تعذر الاتصال")
    assert error.phase is PagePhase.ERROR
    assert error.error_type == "NetworkError"
    assert store.progress("files", loading.generation, 4, 10) is None


def test_page_state_store_reset_invalidates_previous_generation():
    store = PageStateStore()
    request = store.begin("chat")
    reset = store.reset("chat")
    assert reset.phase is PagePhase.IDLE
    assert reset.generation > request.generation
    assert store.cancelled("chat", request.generation) is None


def test_page_state_store_notifies_observers_without_exposing_mutable_state():
    store = PageStateStore()
    events = []
    token = store.subscribe(events.append)
    store.begin("home")
    assert events[-1].snapshot.phase is PagePhase.LOADING
    assert store.unsubscribe(token) is True
    assert store.unsubscribe(token) is False


def test_page_state_widget_switches_loading_empty_error_and_content(app):
    widget = PageStateWidget(page_title="المشاريع")
    loading = PageStateStore().begin("projects")
    widget.show_snapshot(loading)
    assert widget.stack.currentWidget() is widget.loading
    empty_store = PageStateStore()
    empty = empty_store.begin("projects")
    empty = empty_store.empty("projects", empty.generation, "لا توجد مشاريع")
    widget.show_snapshot(empty)
    assert widget.stack.currentWidget() is widget.empty
    error_store = PageStateStore()
    error = error_store.begin("projects")
    error = error_store.error("projects", error.generation, "IOError", "تعذر القراءة")
    widget.show_snapshot(error)
    assert widget.stack.currentWidget() is widget.error
    content = QLabel("Loaded")
    widget.set_content(content)
    ready = error_store.begin("projects")
    ready = error_store.ready("projects", ready.generation)
    widget.show_snapshot(ready)
    assert widget.stack.currentWidget() is content


def test_page_state_presenter_renders_store_changes_and_disposes(app):
    store = PageStateStore()
    widget = PageStateWidget()
    presenter = PageStatePresenter("files", store, widget)
    loading = store.begin("files")
    assert widget.stack.currentWidget() is widget.loading
    store.empty("files", loading.generation, "لا توجد ملفات")
    assert widget.stack.currentWidget() is widget.empty
    presenter.dispose()
    store.begin("files")
    assert widget.stack.currentWidget() is widget.empty


def test_page_load_controller_emits_success_and_progress(app):
    store = PageStateStore()
    controller = PageLoadController(store)
    ready = []
    progress = []
    controller.ready.connect(lambda *args: ready.append(args))
    controller.progress_changed.connect(lambda *args: progress.append(args))

    def loader(*, cancellation, progress):
        progress(1, 2, "تحميل أول")
        cancellation.raise_if_cancelled()
        return ["row-1"]

    generation = controller.load("projects", loader)
    wait_until(lambda: store.get("projects").phase is PagePhase.READY)
    assert store.get("projects").generation == generation
    assert ready[0] == ("projects", ["row-1"])
    assert progress
    controller.cancel_all()


def test_page_load_controller_classifies_empty_results(app):
    store = PageStateStore()
    controller = PageLoadController(store)
    empty = []
    controller.empty.connect(lambda *args: empty.append(args))
    controller.load("search", lambda *, cancellation, progress: [])
    wait_until(lambda: store.get("search").phase is PagePhase.EMPTY)
    assert empty == [("search", [])]


def test_page_load_controller_reports_failures_and_can_retry(app):
    store = PageStateStore()
    controller = PageLoadController(store)
    calls = []
    failed = []

    def loader(*, cancellation, progress):
        calls.append(True)
        if len(calls) == 1:
            raise ValueError("temporary failure")
        return ["recovered"]

    controller.failed.connect(lambda *args: failed.append(args))
    controller.load("agents", loader)
    wait_until(lambda: store.get("agents").phase is PagePhase.ERROR)
    assert failed[0][1] == "ValueError"
    controller.retry("agents")
    wait_until(lambda: store.get("agents").phase is PagePhase.READY)
    assert len(calls) == 2


def test_new_page_request_supersedes_slow_old_result(app):
    store = PageStateStore()
    controller = PageLoadController(store)
    ready = []
    controller.ready.connect(lambda *args: ready.append(args))

    def slow_loader(*, cancellation, progress):
        time.sleep(0.25)
        return ["stale"]

    def fast_loader(*, cancellation, progress):
        return ["current"]

    controller.load("dashboard", slow_loader)
    controller.load("dashboard", fast_loader)
    wait_until(lambda: store.get("dashboard").phase is PagePhase.READY)
    time.sleep(0.3)
    app.processEvents()
    assert ready == [("dashboard", ["current"])]


def test_page_load_controller_cooperative_cancellation(app):
    store = PageStateStore()
    controller = PageLoadController(store)
    cancelled = []
    controller.cancelled.connect(cancelled.append)

    def loader(*, cancellation, progress):
        while not cancellation.wait(0.01):
            pass
        cancellation.raise_if_cancelled()

    controller.load("long-task", loader)
    assert controller.cancel("long-task")
    wait_until(lambda: store.get("long-task").phase is PagePhase.CANCELLED)
    assert cancelled == ["long-task"]
