"""Lifecycle-safe manager for VEIO auxiliary desktop windows.

Window construction, permission checks, visibility, geometry restoration and
close-to-hide behavior are centralized here. The manager does not create
business services or persist state itself.
"""
from __future__ import annotations

import inspect
from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import RLock
from types import MappingProxyType
from typing import Any, Callable, Mapping
from uuid import uuid4

from PySide6.QtCore import QObject, QEvent, QRect, Qt, Signal
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QDialog, QWidget

from .accessibility import AccessibilityContract, apply_accessibility_contract


class WindowError(RuntimeError):
    """Base error for managed desktop windows."""


class WindowPermissionError(WindowError):
    """Window creation was rejected by the caller's policy."""


class WindowLimitError(WindowError):
    """A window reached its configured instance limit."""


@dataclass(frozen=True, slots=True)
class WindowSpec:
    window_id: str
    title: str
    factory: Callable[..., QWidget] = field(compare=False, repr=False)
    description: str = ""
    category: str = "عام"
    singleton: bool = True
    max_instances: int = 1
    close_to_hide: bool = False
    remember_geometry: bool = True
    always_on_top: bool = False
    modal: bool = False
    minimum_size: tuple[int, int] = (320, 220)
    maximum_size: tuple[int, int] = (0, 0)
    permission: str = ""
    metadata: Mapping[str, Any] = field(default_factory=dict, compare=False)

    def __post_init__(self) -> None:
        key = str(self.window_id or "").strip()
        if not key or len(key) > 120:
            raise ValueError("window id must contain 1..120 characters")
        if not str(self.title or "").strip():
            raise ValueError("window title is required")
        if not callable(self.factory):
            raise TypeError("window factory must be callable")
        minimum = tuple(int(x) for x in self.minimum_size)
        maximum = tuple(int(x) for x in self.maximum_size)
        if len(minimum) != 2 or len(maximum) != 2 or min(minimum) < 0 or min(maximum) < 0:
            raise ValueError("window sizes must be non-negative width/height pairs")
        if maximum != (0, 0) and (maximum[0] < minimum[0] or maximum[1] < minimum[1]):
            raise ValueError("maximum window size cannot be smaller than minimum")
        object.__setattr__(self, "window_id", key)
        object.__setattr__(self, "title", str(self.title).strip())
        object.__setattr__(self, "category", str(self.category or "عام").strip())
        object.__setattr__(self, "minimum_size", minimum)
        object.__setattr__(self, "maximum_size", maximum)
        object.__setattr__(self, "max_instances", max(1, int(self.max_instances)))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata or {})))


@dataclass(slots=True)
class WindowRecord:
    instance_id: str
    window_id: str
    widget: QWidget
    created_at: str
    visible: bool = False
    params: Mapping[str, Any] = field(default_factory=dict)


class WindowStateStore:
    """Small in-memory state adapter; persistence remains with the app data layer."""

    def __init__(self) -> None:
        self._states: dict[str, dict[str, Any]] = {}
        self._lock = RLock()

    def save(self, key: str, state: Mapping[str, Any]) -> None:
        with self._lock:
            self._states[str(key)] = dict(state)

    def load(self, key: str) -> dict[str, Any] | None:
        with self._lock:
            value = self._states.get(str(key))
            return dict(value) if value is not None else None

    def remove(self, key: str) -> bool:
        with self._lock:
            return self._states.pop(str(key), None) is not None

    def snapshot(self) -> dict[str, dict[str, Any]]:
        with self._lock:
            return {key: dict(value) for key, value in self._states.items()}


class _ManagedWindowFilter(QObject):
    def __init__(self, manager: "WindowManager", record: WindowRecord, spec: WindowSpec) -> None:
        super().__init__(record.widget)
        self.manager = manager
        self.record = record
        self.spec = spec

    def eventFilter(self, watched, event):
        if watched is not self.record.widget:
            return False
        event_type = event.type()
        if event_type == QEvent.Type.Close:
            if self.spec.close_to_hide and not self.manager._is_forced_close(self.record.instance_id):
                event.ignore()
                watched.hide()
                return True
            self.manager._save_geometry(self.record)
            self.manager._forget(self.record.instance_id)
            return False
        if event_type == QEvent.Type.Show:
            self.record.visible = True
            self.manager.window_visibility_changed.emit(self.record.window_id, True)
        elif event_type == QEvent.Type.Hide:
            self.record.visible = False
            self.manager._save_geometry(self.record)
            self.manager.window_visibility_changed.emit(self.record.window_id, False)
        elif event_type in (QEvent.Type.Move, QEvent.Type.Resize):
            self.manager._save_geometry(self.record)
        return False


class WindowManager(QObject):
    """Owns registered auxiliary windows and their lifecycle."""

    window_opened = Signal(str, str)
    window_closed = Signal(str, str)
    window_visibility_changed = Signal(str, bool)
    window_failed = Signal(str, str)

    def __init__(
        self, parent: QWidget | None = None, *, state_store: WindowStateStore | None = None,
        permission_check: Callable[[WindowSpec], bool] | None = None,
    ) -> None:
        super().__init__(parent)
        self.parent_widget = parent
        self.state_store = state_store or WindowStateStore()
        self.permission_check = permission_check or (lambda _spec: True)
        self._specs: dict[str, WindowSpec] = {}
        self._records: dict[str, WindowRecord] = {}
        self._filters: dict[str, _ManagedWindowFilter] = {}
        self._forced_closes: set[str] = set()
        self._lock = RLock()

    def register(self, spec: WindowSpec, *, replace_existing: bool = False) -> None:
        if not isinstance(spec, WindowSpec):
            raise TypeError("register expects WindowSpec")
        if spec.window_id in self._specs and not replace_existing:
            raise ValueError("window spec already registered")
        self._specs[spec.window_id] = spec

    def unregister(self, window_id: str, *, close: bool = False) -> bool:
        key = str(window_id)
        if key not in self._specs:
            return False
        if self.instances(key) and not close:
            raise WindowError("cannot unregister a window while instances are open")
        if close:
            for record in tuple(self._records.values()):
                if record.window_id == key:
                    self.close(record.instance_id)
        self._specs.pop(key, None)
        return True

    def spec(self, window_id: str) -> WindowSpec:
        try:
            return self._specs[str(window_id)]
        except KeyError as error:
            raise KeyError(f"unknown window: {window_id}") from error

    def open(
        self, window_id: str, *, params: Mapping[str, Any] | None = None,
        force_new: bool = False,
    ) -> QWidget:
        spec = self.spec(window_id)
        try:
            allowed = self.permission_check(spec)
        except Exception as error:
            self.window_failed.emit(spec.window_id, type(error).__name__ + ": " + str(error))
            raise
        if not allowed:
            self.window_failed.emit(spec.window_id, "permission denied")
            raise WindowPermissionError(spec.permission or spec.window_id)
        existing = self.instances(spec.window_id)
        if spec.singleton and existing and not force_new:
            widget = existing[0].widget
            widget.show()
            widget.raise_()
            widget.activateWindow()
            return widget
        if len(existing) >= spec.max_instances:
            raise WindowLimitError(spec.window_id)
        widget = None
        try:
            widget = self._create_widget(spec, dict(params or {}))
            if not isinstance(widget, QWidget):
                raise TypeError("window factory must return QWidget")
            widget.setWindowTitle(spec.title)
            widget.setObjectName(widget.objectName() or "veioWindow_" + spec.window_id.replace(".", "_"))
            widget.setMinimumSize(*spec.minimum_size)
            if spec.maximum_size != (0, 0):
                widget.setMaximumSize(*spec.maximum_size)
            if spec.always_on_top:
                widget.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)
            if isinstance(widget, QDialog) and spec.modal:
                widget.setModal(True)
            apply_accessibility_contract(
                widget,
                AccessibilityContract(
                    name=spec.title, description=spec.description,
                    role="dialog" if spec.modal else "window",
                    focusable=True,
                ),
            )
            instance_id = spec.window_id if spec.singleton else f"{spec.window_id}:{uuid4().hex}"
            record = WindowRecord(
                instance_id, spec.window_id, widget,
                datetime.now(timezone.utc).isoformat(),
                params=MappingProxyType(dict(params or {})),
            )
            self._records[instance_id] = record
            event_filter = _ManagedWindowFilter(self, record, spec)
            widget.installEventFilter(event_filter)
            self._filters[instance_id] = event_filter
            if spec.remember_geometry:
                self._restore_geometry(record)
            self.window_opened.emit(spec.window_id, instance_id)
            if spec.modal and isinstance(widget, QDialog):
                widget.open()
            else:
                widget.show()
            widget.raise_()
            widget.activateWindow()
            return widget
        except Exception as error:
            if isinstance(widget, QWidget):
                record = next(
                    (item for item in self._records.values() if item.widget is widget),
                    None,
                )
                if record is not None:
                    self._forget(record.instance_id)
                try:
                    widget.hide()
                    widget.deleteLater()
                except RuntimeError:
                    pass
            self.window_failed.emit(spec.window_id, type(error).__name__ + ": " + str(error))
            raise

    def toggle(self, window_id: str, *, params: Mapping[str, Any] | None = None) -> QWidget:
        existing = self.instances(window_id)
        if existing and existing[0].visible:
            self.hide(existing[0].instance_id)
            return existing[0].widget
        return self.open(window_id, params=params)

    def get(self, window_id_or_instance: str) -> QWidget | None:
        key = str(window_id_or_instance)
        record = self._records.get(key)
        if record is not None:
            return record.widget
        instances = self.instances(key)
        return instances[0].widget if instances else None

    def instances(self, window_id: str) -> tuple[WindowRecord, ...]:
        key = str(window_id)
        return tuple(record for record in self._records.values() if record.window_id == key)

    def hide(self, window_id_or_instance: str) -> bool:
        record = self._resolve_record(window_id_or_instance)
        if record is None:
            return False
        record.widget.hide()
        return True

    def show(self, window_id_or_instance: str) -> bool:
        record = self._resolve_record(window_id_or_instance)
        if record is None:
            return False
        record.widget.show()
        record.widget.raise_()
        record.widget.activateWindow()
        return True

    def close(self, window_id_or_instance: str) -> bool:
        record = self._resolve_record(window_id_or_instance)
        if record is None:
            return False
        self._forced_closes.add(record.instance_id)
        try:
            record.widget.close()
        finally:
            self._forced_closes.discard(record.instance_id)
            self._forget(record.instance_id)
        return True

    def close_all(self, *, window_id: str | None = None) -> int:
        records = tuple(self._records.values())
        if window_id is not None:
            records = tuple(item for item in records if item.window_id == str(window_id))
        for record in records:
            self.close(record.instance_id)
        return len(records)

    def snapshot(self) -> dict[str, Any]:
        return {
            "registered": sorted(self._specs),
            "open_windows": [
                {
                    "window_id": item.window_id,
                    "instance_id": item.instance_id,
                    "visible": item.visible,
                    "created_at": item.created_at,
                }
                for item in self._records.values()
            ],
        }

    def _resolve_record(self, key: str) -> WindowRecord | None:
        record = self._records.get(str(key))
        if record is not None:
            return record
        matches = self.instances(str(key))
        return matches[0] if matches else None

    def _create_widget(self, spec: WindowSpec, params: dict[str, Any]) -> QWidget:
        factory = spec.factory
        try:
            signature = inspect.signature(factory)
        except (TypeError, ValueError):
            return factory()
        for args, kwargs in (
            ((), {"parent": self.parent_widget, "params": params}),
            ((self.parent_widget, params), {}),
            ((self.parent_widget,), {}),
            ((), {}),
        ):
            try:
                signature.bind(*args, **kwargs)
            except TypeError:
                continue
            return factory(*args, **kwargs)
        raise TypeError("window factory must accept no args, parent, or parent and params")

    def _restore_geometry(self, record: WindowRecord) -> None:
        saved = self.state_store.load(record.window_id)
        if not saved:
            return
        try:
            x, y, width, height = (int(saved[key]) for key in ("x", "y", "width", "height"))
            if width <= 0 or height <= 0:
                return
            rect = QRect(x, y, width, height)
            screen = QGuiApplication.screenAt(rect.center()) or QGuiApplication.primaryScreen()
            if screen is not None:
                available = screen.availableGeometry()
                width = min(width, available.width())
                height = min(height, available.height())
                x = min(max(x, available.left()), available.right() - width + 1)
                y = min(max(y, available.top()), available.bottom() - height + 1)
                rect = QRect(x, y, width, height)
            record.widget.setGeometry(rect)
        except (KeyError, TypeError, ValueError):
            return

    def _save_geometry(self, record: WindowRecord) -> None:
        spec = self._specs.get(record.window_id)
        if spec is None or not spec.remember_geometry:
            return
        try:
            rect = record.widget.geometry()
            if rect.width() > 0 and rect.height() > 0:
                self.state_store.save(record.window_id, {
                    "x": rect.x(), "y": rect.y(),
                    "width": rect.width(), "height": rect.height(),
                })
        except RuntimeError:
            return

    def _is_forced_close(self, instance_id: str) -> bool:
        return str(instance_id) in self._forced_closes

    def _forget(self, instance_id: str) -> None:
        record = self._records.pop(str(instance_id), None)
        self._filters.pop(str(instance_id), None)
        if record is not None:
            self._save_geometry(record)
            self.window_closed.emit(record.window_id, record.instance_id)


__all__ = [
    "WindowError", "WindowLimitError", "WindowManager", "WindowPermissionError",
    "WindowRecord", "WindowSpec", "WindowStateStore",
]
