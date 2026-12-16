"""Persistent in-session notification models and desktop notification center.

The store is intentionally storage-agnostic. The app may persist snapshots
through its existing data layer; this module never creates a second database.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from enum import Enum
from threading import RLock
from types import MappingProxyType
from typing import Any, Callable, Iterable, Mapping
from uuid import uuid4
from weakref import ref as weakref_ref

from PySide6.QtCore import Qt, QObject, Signal
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QScrollArea, QToolButton, QVBoxLayout, QWidget,
)

from .accessibility import AccessibilityContract, apply_accessibility_contract
from .controls import ActionButton, EmptyState, SearchField, StatusBadge


class NotificationLevel(str, Enum):
    INFO = "info"
    SUCCESS = "success"
    WARNING = "warning"
    ERROR = "error"


class NotificationFilter(str, Enum):
    ALL = "all"
    UNREAD = "unread"
    ERRORS = "errors"
    ACTIONS = "actions"


@dataclass(frozen=True, slots=True)
class Notification:
    notification_id: str
    title: str
    body: str = ""
    level: NotificationLevel = NotificationLevel.INFO
    source: str = "VEIO"
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    read: bool = False
    archived: bool = False
    action_id: str = ""
    action_label: str = ""
    metadata: Mapping[str, Any] = field(default_factory=dict, compare=False)

    def __post_init__(self) -> None:
        identity = str(self.notification_id or "").strip()
        if not identity:
            raise ValueError("notification id is required")
        if not str(self.title or "").strip():
            raise ValueError("notification title is required")
        object.__setattr__(self, "notification_id", identity)
        object.__setattr__(self, "title", str(self.title).strip())
        object.__setattr__(self, "body", str(self.body or ""))
        object.__setattr__(self, "source", str(self.source or "VEIO").strip())
        object.__setattr__(self, "level", NotificationLevel(self.level))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata or {})))
        if self.action_label and not self.action_id:
            raise ValueError("action label requires an action id")


@dataclass(frozen=True, slots=True)
class NotificationEvent:
    event: str
    notification_id: str = ""
    revision: int = 0


class NotificationStore:
    """Thread-safe bounded notification collection with explicit read/archive state."""

    def __init__(self, max_items: int = 500) -> None:
        self._max_items = max(10, int(max_items))
        self._items: dict[str, Notification] = {}
        self._order: list[str] = []
        self._listeners: dict[str, Callable[[NotificationEvent], Any]] = {}
        self._revision = 0
        self._lock = RLock()

    @property
    def revision(self) -> int:
        with self._lock:
            return self._revision

    def subscribe(self, callback: Callable[[NotificationEvent], Any]) -> str:
        if not callable(callback):
            raise TypeError("notification listener must be callable")
        key = uuid4().hex
        with self._lock:
            self._listeners[key] = callback
        return key

    def unsubscribe(self, token: str) -> bool:
        with self._lock:
            return self._listeners.pop(str(token), None) is not None

    def add(self, item: Notification) -> Notification:
        if not isinstance(item, Notification):
            raise TypeError("add expects Notification")
        with self._lock:
            if item.notification_id in self._items:
                raise ValueError("notification id already exists")
            self._items[item.notification_id] = item
            self._order.insert(0, item.notification_id)
            self._trim_locked()
            event = self._event_locked("added", item.notification_id)
        self._publish(event)
        return item

    def create(
        self, title: str, body: str = "", *,
        level: NotificationLevel | str = NotificationLevel.INFO,
        source: str = "VEIO", action_id: str = "", action_label: str = "",
        metadata: Mapping[str, Any] | None = None,
        notification_id: str | None = None,
    ) -> Notification:
        item = Notification(
            notification_id or uuid4().hex, title, body, NotificationLevel(level),
            source, action_id=action_id, action_label=action_label,
            metadata=metadata or {},
        )
        return self.add(item)

    def get(self, notification_id: str) -> Notification | None:
        with self._lock:
            return self._items.get(str(notification_id))

    def list(
        self, *, filter_by: NotificationFilter | str = NotificationFilter.ALL,
        source: str = "", include_archived: bool = False,
        query: str = "", limit: int | None = None,
    ) -> list[Notification]:
        mode = NotificationFilter(filter_by)
        needle = str(query or "").strip().casefold()
        with self._lock:
            items = [self._items[key] for key in self._order if key in self._items]
        result = []
        for item in items:
            if item.archived and not include_archived:
                continue
            if source and item.source.casefold() != str(source).casefold():
                continue
            if mode is NotificationFilter.UNREAD and item.read:
                continue
            if mode is NotificationFilter.ERRORS and item.level not in (
                NotificationLevel.ERROR, NotificationLevel.WARNING,
            ):
                continue
            if mode is NotificationFilter.ACTIONS and not item.action_id:
                continue
            if needle and needle not in " ".join((item.title, item.body, item.source)).casefold():
                continue
            result.append(item)
        return result[:max(0, int(limit))] if limit is not None else result

    def mark_read(self, notification_id: str, read: bool = True) -> bool:
        key = str(notification_id)
        with self._lock:
            item = self._items.get(key)
            if item is None or item.read == bool(read):
                return False
            self._items[key] = replace(item, read=bool(read))
            event = self._event_locked("read" if read else "unread", key)
        self._publish(event)
        return True

    def mark_all_read(self, *, source: str = "") -> int:
        changed = []
        with self._lock:
            for key in self._order:
                item = self._items[key]
                if not item.read and (not source or item.source.casefold() == source.casefold()):
                    self._items[key] = replace(item, read=True)
                    changed.append(key)
            event = self._event_locked("read_all") if changed else None
        if event:
            self._publish(event)
        return len(changed)

    def archive(self, notification_id: str, archived: bool = True) -> bool:
        key = str(notification_id)
        with self._lock:
            item = self._items.get(key)
            if item is None or item.archived == bool(archived):
                return False
            self._items[key] = replace(item, archived=bool(archived))
            event = self._event_locked("archived" if archived else "restored", key)
        self._publish(event)
        return True

    def dismiss(self, notification_id: str) -> bool:
        key = str(notification_id)
        with self._lock:
            if self._items.pop(key, None) is None:
                return False
            self._order.remove(key)
            event = self._event_locked("dismissed", key)
        self._publish(event)
        return True

    def clear_archived(self) -> int:
        with self._lock:
            keys = [key for key in self._order if self._items[key].archived]
            for key in keys:
                self._items.pop(key, None)
                self._order.remove(key)
            event = self._event_locked("cleared_archived") if keys else None
        if event:
            self._publish(event)
        return len(keys)

    def unread_count(self) -> int:
        with self._lock:
            return sum(not item.read and not item.archived for item in self._items.values())

    def counts(self) -> dict[str, int]:
        with self._lock:
            active = [item for item in self._items.values() if not item.archived]
        return {
            "total": len(active),
            "unread": sum(not item.read for item in active),
            "errors": sum(item.level in (NotificationLevel.ERROR, NotificationLevel.WARNING) for item in active),
            "actions": sum(bool(item.action_id) for item in active),
            "archived": sum(item.archived for item in self._items.values()),
        }

    def group_by_day(self, items: Iterable[Notification] | None = None) -> dict[str, list[Notification]]:
        source = list(items) if items is not None else self.list()
        groups: dict[str, list[Notification]] = {}
        for item in source:
            try:
                parsed = datetime.fromisoformat(item.created_at.replace("Z", "+00:00"))
                key = parsed.astimezone().date().isoformat()
            except (ValueError, TypeError):
                key = "unknown"
            groups.setdefault(key, []).append(item)
        return groups

    def snapshot(self, *, include_body: bool = False) -> dict[str, Any]:
        with self._lock:
            items = [self._items[key] for key in self._order if key in self._items]
            revision = self._revision
        return {
            "revision": revision,
            "counts": self.counts(),
            "items": [
                {
                    "notification_id": item.notification_id,
                    "title": item.title,
                    "body": item.body if include_body else "",
                    "level": item.level.value,
                    "source": item.source,
                    "created_at": item.created_at,
                    "read": item.read,
                    "archived": item.archived,
                    "action_id": item.action_id,
                    "action_label": item.action_label,
                }
                for item in items
            ],
        }

    def _trim_locked(self) -> None:
        while len(self._order) > self._max_items:
            candidate = next(
                (key for key in reversed(self._order) if self._items[key].archived),
                self._order[-1],
            )
            self._order.remove(candidate)
            self._items.pop(candidate, None)

    def _event_locked(self, event: str, notification_id: str = "") -> NotificationEvent:
        self._revision += 1
        return NotificationEvent(event, notification_id, self._revision)

    def _publish(self, event: NotificationEvent) -> None:
        with self._lock:
            listeners = tuple(self._listeners.values())
        for callback in listeners:
            try:
                callback(event)
            except Exception:
                continue


class NotificationCard(QFrame):
    """One persistent notification row with mark-read, action and dismiss."""

    action_requested = Signal(str, str)
    read_requested = Signal(str, bool)
    dismiss_requested = Signal(str)

    def __init__(self, item: Notification, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.item = item
        self.setObjectName("veioNotificationCard")
        self.setProperty("level", item.level.value)
        self.setProperty("read", item.read)
        self.title_label = QLabel(item.title, self)
        self.title_label.setObjectName("veioNotificationTitle")
        self.body_label = QLabel(item.body, self)
        self.body_label.setObjectName("veioNotificationBody")
        self.body_label.setWordWrap(True)
        self.body_label.setVisible(bool(item.body))
        self.source_label = QLabel(item.source, self)
        self.source_label.setObjectName("veioNotificationSource")
        self.level_badge = StatusBadge(item.level.value, self, status=item.level.value)
        self.read_button = QToolButton(self)
        self.read_button.setText("تمت القراءة" if not item.read else "غير مقروء")
        self.read_button.setObjectName("veioNotificationRead")
        self.read_button.clicked.connect(
            lambda: self.read_requested.emit(item.notification_id, not item.read)
        )
        self.dismiss_button = QToolButton(self)
        self.dismiss_button.setText("×")
        self.dismiss_button.setToolTip("إزالة الإشعار")
        self.dismiss_button.clicked.connect(
            lambda: self.dismiss_requested.emit(item.notification_id)
        )
        top = QHBoxLayout()
        top.addWidget(self.level_badge)
        top.addWidget(self.title_label, 1)
        top.addWidget(self.read_button)
        top.addWidget(self.dismiss_button)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(6)
        layout.addLayout(top)
        layout.addWidget(self.body_label)
        layout.addWidget(self.source_label)
        self.action_button = None
        if item.action_id:
            self.action_button = ActionButton(item.action_label or "فتح", self)
            self.action_button.clicked.connect(
                lambda: self.action_requested.emit(item.notification_id, item.action_id)
            )
            layout.addWidget(self.action_button)
        apply_accessibility_contract(
            self,
            AccessibilityContract(
                name=item.title,
                description=item.body or item.source,
                role="listitem",
                focusable=True,
            ),
        )


class NotificationBellButton(QToolButton):
    """Toolbar notification button with bounded unread count."""

    activated = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("veioNotificationBell")
        self.setText("الإشعارات")
        self.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.clicked.connect(self.activated)
        self.set_count(0)
        apply_accessibility_contract(
            self,
            AccessibilityContract(name="مركز الإشعارات", description="عرض الإشعارات غير المقروءة", role="navigation"),
        )

    def set_count(self, count: int) -> None:
        number = max(0, int(count))
        self.setProperty("unreadCount", number)
        self.setProperty("hasUnread", number > 0)
        self.setToolTip(f"الإشعارات غير المقروءة: {number}")
        self.setAccessibleDescription(self.toolTip())
        self.style().unpolish(self)
        self.style().polish(self)


class NotificationCenterWidget(QWidget):
    """Filterable notification inbox with read/archive state delegated to store."""

    action_requested = Signal(str, str)
    changed = Signal()

    def __init__(self, store: NotificationStore, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        if not isinstance(store, NotificationStore):
            raise TypeError("notification center requires NotificationStore")
        self.store = store
        self.setObjectName("veioNotificationCenter")
        self.search = SearchField(
            "ابحث في الإشعارات…", self, delay_ms=180,
            accessible_name="البحث في الإشعارات",
        )
        self.search.query_changed.connect(lambda _query: self.refresh())
        self.filter_buttons: dict[str, QToolButton] = {}
        self._filter = NotificationFilter.ALL
        self._body = QWidget(self)
        self._list_layout = QVBoxLayout(self._body)
        self._list_layout.setContentsMargins(0, 0, 0, 0)
        self._list_layout.setSpacing(8)
        self.scroll = QScrollArea(self)
        self.scroll.setWidgetResizable(True)
        self.scroll.setWidget(self._body)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.empty = EmptyState("لا توجد إشعارات", "ستظهر هنا تنبيهات VEIO وتحديثات المهام")
        self.empty.setVisible(False)
        self.count_label = QLabel("", self)
        self.count_label.setObjectName("veioNotificationCount")
        self.mark_all_button = ActionButton("تحديد الكل كمقروء", self)
        self.mark_all_button.clicked.connect(self._mark_all)
        filters = QHBoxLayout()
        for key, title in (
            (NotificationFilter.ALL, "الكل"),
            (NotificationFilter.UNREAD, "غير مقروء"),
            (NotificationFilter.ERRORS, "التنبيهات"),
            (NotificationFilter.ACTIONS, "تحتاج إجراء"),
        ):
            button = QToolButton(self)
            button.setText(title)
            button.setCheckable(True)
            button.setProperty("filter", key.value)
            button.clicked.connect(lambda _checked=False, value=key: self.set_filter(value))
            self.filter_buttons[key.value] = button
            filters.addWidget(button)
        filters.addStretch(1)
        header = QHBoxLayout()
        header.addWidget(self.count_label, 1)
        header.addWidget(self.mark_all_button)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(header)
        layout.addWidget(self.search)
        layout.addLayout(filters)
        layout.addWidget(self.empty)
        layout.addWidget(self.scroll, 1)
        self_ref = weakref_ref(self)
        def _notify(_event: NotificationEvent) -> None:
            widget = self_ref()
            if widget is not None:
                widget.changed.emit()
        self._subscription = store.subscribe(_notify)
        subscription = self._subscription
        self.destroyed.connect(
            lambda *_args, source=store, token=subscription: source.unsubscribe(token)
        )
        self.changed.connect(self.refresh)
        self.set_filter(NotificationFilter.ALL, emit=False)
        self.refresh()
        apply_accessibility_contract(
            self,
            AccessibilityContract(name="مركز الإشعارات", description="إدارة التنبيهات والمهام التي تحتاج إلى انتباه", role="region"),
        )

    def set_filter(self, value: NotificationFilter | str, *, emit: bool = True) -> None:
        self._filter = NotificationFilter(value)
        for key, button in self.filter_buttons.items():
            button.blockSignals(True)
            button.setChecked(key == self._filter.value)
            button.blockSignals(False)
        if emit:
            self.refresh()

    def refresh(self) -> None:
        items = self.store.list(filter_by=self._filter, query=self.search.text())
        while self._list_layout.count():
            entry = self._list_layout.takeAt(0)
            widget = entry.widget()
            if widget is not None:
                widget.deleteLater()
        for item in items:
            card = NotificationCard(item, self._body)
            card.action_requested.connect(self.action_requested)
            card.read_requested.connect(self._mark_one)
            card.dismiss_requested.connect(self._dismiss_one)
            self._list_layout.addWidget(card)
        self._list_layout.addStretch(1)
        self.empty.setVisible(not items)
        self.scroll.setVisible(bool(items))
        counts = self.store.counts()
        self.count_label.setText(f"{counts['unread']} غير مقروءة من {counts['total']}")
        self.mark_all_button.setEnabled(counts["unread"] > 0)

    def mark_all_read(self) -> int:
        return self.store.mark_all_read()

    def dispose(self) -> None:
        self.store.unsubscribe(self._subscription)

    def _mark_all(self) -> None:
        self.mark_all_read()

    def _mark_one(self, notification_id: str, read: bool) -> None:
        self.store.mark_read(notification_id, read)

    def _dismiss_one(self, notification_id: str) -> None:
        self.store.dismiss(notification_id)


class NotificationController(QObject):
    """Binds store events to a bell and routes action requests to app-owned handlers."""

    unread_changed = Signal(int)
    action_failed = Signal(str, str)
    store_changed = Signal()

    def __init__(
        self, store: NotificationStore, bell: NotificationBellButton | None = None,
        parent=None, *, handlers: Mapping[str, Callable[[Notification], Any]] | None = None,
    ) -> None:
        super().__init__(parent)
        self.store = store
        self.bell = bell
        self.handlers = dict(handlers or {})
        self._subscription = store.subscribe(self._on_store_event)
        self.store_changed.connect(self._refresh_unread)
        self._refresh_unread()

    def register_handler(self, action_id: str, callback: Callable[[Notification], Any]) -> None:
        key = str(action_id).strip()
        if not key or not callable(callback):
            raise ValueError("valid action id and callback are required")
        self.handlers[key] = callback

    def dispatch(self, notification_id: str, action_id: str) -> Any:
        item = self.store.get(notification_id)
        if item is None or item.action_id != action_id:
            self.action_failed.emit(str(action_id), "notification action is unavailable")
            return None
        callback = self.handlers.get(str(action_id))
        if callback is None:
            self.action_failed.emit(str(action_id), "no handler is registered")
            return None
        try:
            result = callback(item)
            self.store.mark_read(item.notification_id, True)
            return result
        except Exception as error:
            self.action_failed.emit(str(action_id), type(error).__name__ + ": " + str(error))
            return None

    def close(self) -> None:
        self.store.unsubscribe(self._subscription)

    def _on_store_event(self, _event: NotificationEvent) -> None:
        # Store mutations may originate in workers; let Qt marshal this signal
        # to the controller's GUI thread before touching widgets.
        self.store_changed.emit()

    def _refresh_unread(self) -> None:
        count = self.store.unread_count()
        if self.bell is not None:
            self.bell.set_count(count)
        self.unread_changed.emit(count)


__all__ = [
    "Notification", "NotificationCard", "NotificationController",
    "NotificationEvent", "NotificationFilter", "NotificationLevel",
    "NotificationBellButton", "NotificationCenterWidget", "NotificationStore",
]
