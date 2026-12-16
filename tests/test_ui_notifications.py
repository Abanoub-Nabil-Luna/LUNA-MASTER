"""Tests for the in-session notification store and Qt inbox."""
from __future__ import annotations

import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from datetime import datetime, timezone

import pytest
from PySide6.QtWidgets import QApplication

from modules.ui.notifications import (
    Notification, NotificationCard, NotificationCenterWidget,
    NotificationController, NotificationFilter, NotificationLevel,
    NotificationBellButton, NotificationStore,
)


@pytest.fixture(scope="module")
def app():
    instance = QApplication.instance() or QApplication([])
    yield instance


def item(key="n1", title="Task finished", **kwargs):
    return Notification(key, title, **kwargs)


def test_notification_validates_id_title_level_and_action_contract():
    with pytest.raises(ValueError):
        Notification("", "Title")
    with pytest.raises(ValueError):
        Notification("n1", " ")
    with pytest.raises(ValueError):
        Notification("n2", "Title", action_label="Open")
    with pytest.raises(ValueError):
        Notification("n3", "Title", level="unknown")


def test_notification_metadata_is_immutable():
    notification = Notification("n1", "Title", metadata={"source_id": "s1"})
    with pytest.raises(TypeError):
        notification.metadata["source_id"] = "s2"


def test_store_adds_and_rejects_duplicate_ids():
    store = NotificationStore()
    created = store.create("Saved", "Project updated", notification_id="saved")
    assert store.get("saved") is created
    with pytest.raises(ValueError):
        store.add(created)


def test_store_filters_unread_errors_actions_source_and_query():
    store = NotificationStore()
    store.create("Ready", "All good", source="sync", level="success")
    store.create("Connection issue", "Retry required", source="sync", level="warning")
    store.create("Review file", "A file needs review", source="files", action_id="files.review", action_label="Review")
    assert len(store.list()) == 3
    assert len(store.list(filter_by=NotificationFilter.UNREAD)) == 3
    assert [x.title for x in store.list(filter_by="errors")] == ["Connection issue"]
    assert [x.title for x in store.list(filter_by="actions")] == ["Review file"]
    assert [x.title for x in store.list(source="sync")] == ["Connection issue", "Ready"]
    assert [x.title for x in store.list(query="retry")] == ["Connection issue"]


def test_store_read_archive_restore_and_dismiss_transitions():
    store = NotificationStore()
    store.create("One", notification_id="one")
    assert store.unread_count() == 1
    assert store.mark_read("one") is True
    assert store.mark_read("one") is False
    assert store.unread_count() == 0
    assert store.mark_read("one", False) is True
    assert store.archive("one") is True
    assert store.unread_count() == 0
    assert store.list() == []
    assert len(store.list(include_archived=True)) == 1
    assert store.archive("one", False) is True
    assert store.dismiss("one") is True
    assert store.dismiss("one") is False


def test_store_mark_all_read_can_be_scoped_to_source():
    store = NotificationStore()
    store.create("A", source="files")
    store.create("B", source="sync")
    assert store.mark_all_read(source="files") == 1
    assert store.unread_count() == 1
    assert store.mark_all_read() == 1
    assert store.unread_count() == 0


def test_store_clears_archived_and_keeps_active_notifications():
    store = NotificationStore()
    store.create("Keep", notification_id="keep")
    store.create("Archive", notification_id="archive")
    store.archive("archive")
    assert store.clear_archived() == 1
    assert [x.notification_id for x in store.list()] == ["keep"]


def test_store_bounds_history_by_evicting_oldest_items():
    store = NotificationStore(max_items=10)
    for index in range(12):
        store.create(f"Notification {index}", notification_id=str(index))
    assert len(store.list()) == 10
    assert store.get("0") is None
    assert store.get("11") is not None


def test_store_groups_by_local_day_and_handles_invalid_timestamps():
    store = NotificationStore()
    today = datetime.now(timezone.utc).isoformat()
    store.add(item("today", "Today", created_at=today))
    store.add(item("invalid", "Invalid", created_at="not-a-date"))
    groups = store.group_by_day()
    assert "unknown" in groups
    assert sum(len(values) for values in groups.values()) == 2


def test_store_snapshot_redacts_body_by_default():
    store = NotificationStore()
    store.create("Secret title", "private body")
    snapshot = store.snapshot()
    assert snapshot["items"][0]["body"] == ""
    assert store.snapshot(include_body=True)["items"][0]["body"] == "private body"


def test_store_observer_errors_do_not_break_mutations():
    store = NotificationStore()
    events = []
    store.subscribe(lambda _event: (_ for _ in ()).throw(RuntimeError("observer")))
    store.subscribe(events.append)
    store.create("Saved", notification_id="saved")
    assert events[0].event == "added"
    assert events[0].notification_id == "saved"


def test_notification_card_emits_read_dismiss_and_action_ids(app):
    card = NotificationCard(item(
        "job-1", "Review needed", body="Check the result",
        action_id="review.open", action_label="Open",
    ))
    actions, reads, dismissed = [], [], []
    card.action_requested.connect(lambda *args: actions.append(args))
    card.read_requested.connect(lambda *args: reads.append(args))
    card.dismiss_requested.connect(dismissed.append)
    card.read_button.click()
    card.findChildren(__import__("PySide6.QtWidgets", fromlist=["QToolButton"]).QToolButton)[-1].click()
    card.dismiss_button.click()
    assert reads == [("job-1", True)]
    assert actions == [("job-1", "review.open")]
    assert dismissed == ["job-1"]


def test_notification_bell_exposes_unread_count(app):
    bell = NotificationBellButton()
    bell.set_count(8)
    assert bell.property("unreadCount") == 8
    assert bell.property("hasUnread") is True
    bell.set_count(0)
    assert bell.property("hasUnread") is False


def test_notification_center_filters_and_updates_after_store_mutation(app):
    store = NotificationStore()
    store.create("File ready", "Export complete", level="success", notification_id="file")
    store.create("Connection error", "Retry sync", level="error", notification_id="error")
    center = NotificationCenterWidget(store)
    assert center._list_layout.count() == 3  # two cards plus trailing stretch
    center.set_filter(NotificationFilter.ERRORS)
    assert center._list_layout.count() == 2
    center.set_filter(NotificationFilter.UNREAD)
    store.mark_read("error")
    assert center._list_layout.count() == 2
    center.search.setText("File")
    center.search.flush()
    assert center._list_layout.count() == 2
    center.dispose()


def test_notification_center_mark_all_and_action_dispatch(app):
    store = NotificationStore()
    store.create("Open report", action_id="report.open", action_label="Open", notification_id="report")
    center = NotificationCenterWidget(store)
    actions = []
    center.action_requested.connect(lambda *args: actions.append(args))
    card = center._list_layout.itemAt(0).widget()
    card.findChildren(__import__("modules.ui.controls", fromlist=["ActionButton"]).ActionButton)[0].click()
    assert actions == [("report", "report.open")]
    assert center.mark_all_read() == 1
    assert store.unread_count() == 0
    center.dispose()


def test_notification_controller_updates_bell_and_dispatches_owned_handlers(app):
    store = NotificationStore()
    bell = NotificationBellButton()
    opened = []
    controller = NotificationController(
        store, bell, handlers={"task.open": lambda notification: opened.append(notification.notification_id) or "ok"},
    )
    store.create("Task", action_id="task.open", action_label="Open", notification_id="task")
    assert bell.property("unreadCount") == 1
    assert controller.dispatch("task", "task.open") == "ok"
    assert opened == ["task"]
    assert bell.property("unreadCount") == 0
    controller.close()


def test_notification_controller_rejects_mismatched_or_missing_actions(app):
    store = NotificationStore()
    store.create("Task", action_id="task.open", action_label="Open", notification_id="task")
    controller = NotificationController(store)
    failures = []
    controller.action_failed.connect(lambda *args: failures.append(args))
    assert controller.dispatch("task", "other.action") is None
    assert controller.dispatch("task", "task.open") is None
    assert len(failures) == 2
    controller.close()
