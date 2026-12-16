"""Dockable panel registry and splitter-based desktop panel manager."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from threading import RLock
from types import MappingProxyType
from typing import Any, Callable, Iterable, Mapping

from PySide6.QtCore import Qt, Signal, QObject
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QPushButton, QSplitter, QVBoxLayout, QWidget,
)

from .accessibility import AccessibilityContract, apply_accessibility_contract


class PanelError(RuntimeError):
    """Base panel lifecycle error."""


class PanelPlacement(str, Enum):
    LEFT = "left"
    RIGHT = "right"
    TOP = "top"
    BOTTOM = "bottom"
    FLOATING = "floating"


@dataclass(frozen=True, slots=True)
class PanelSpec:
    panel_id: str
    title: str
    factory: Callable[..., QWidget] = field(compare=False, repr=False)
    placement: PanelPlacement = PanelPlacement.RIGHT
    description: str = ""
    default_visible: bool = False
    closable: bool = True
    collapsible: bool = True
    minimum_size: tuple[int, int] = (180, 120)
    default_size: int = 280
    priority: int = 100
    metadata: Mapping[str, Any] = field(default_factory=dict, compare=False)

    def __post_init__(self) -> None:
        key = str(self.panel_id or "").strip()
        if not key or not str(self.title or "").strip() or not callable(self.factory):
            raise ValueError("panel id, title and factory are required")
        minimum = tuple(int(x) for x in self.minimum_size)
        if len(minimum) != 2 or min(minimum) < 0:
            raise ValueError("panel minimum size must be a non-negative pair")
        object.__setattr__(self, "panel_id", key)
        object.__setattr__(self, "title", str(self.title).strip())
        object.__setattr__(self, "placement", PanelPlacement(self.placement))
        object.__setattr__(self, "minimum_size", minimum)
        object.__setattr__(self, "default_size", max(80, min(1600, int(self.default_size))))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata or {})))


class PanelRegistry:
    """Catalog of stable panel definitions."""

    def __init__(self) -> None:
        self._items: dict[str, PanelSpec] = {}
        self._revision = 0

    @property
    def revision(self) -> int:
        return self._revision

    def register(self, spec: PanelSpec, *, replace_existing: bool = False) -> None:
        if not isinstance(spec, PanelSpec):
            raise TypeError("register expects PanelSpec")
        if spec.panel_id in self._items and not replace_existing:
            raise ValueError("panel already registered")
        self._items[spec.panel_id] = spec
        self._revision += 1

    def unregister(self, panel_id: str) -> bool:
        removed = self._items.pop(str(panel_id), None)
        if removed is not None:
            self._revision += 1
            return True
        return False

    def get(self, panel_id: str) -> PanelSpec:
        try:
            return self._items[str(panel_id)]
        except KeyError as error:
            raise KeyError(f"unknown panel: {panel_id}") from error

    def list(self, placement: PanelPlacement | str | None = None) -> tuple[PanelSpec, ...]:
        items = tuple(self._items.values())
        if placement is not None:
            selected = PanelPlacement(placement)
            items = tuple(item for item in items if item.placement is selected)
        return tuple(sorted(items, key=lambda item: (item.priority, item.title.casefold())))


class PanelFrame(QFrame):
    """Panel container with collapse and close controls."""

    close_requested = Signal(str)
    collapse_requested = Signal(str, bool)

    def __init__(self, spec: PanelSpec, content: QWidget, parent=None) -> None:
        super().__init__(parent)
        self.spec = spec
        self.content = content
        self.setObjectName("veioPanel_" + spec.panel_id.replace(".", "_"))
        self.header = QFrame(self)
        self.header.setObjectName("veioPanelHeader")
        self.title_label = QLabel(spec.title, self.header)
        self.title_label.setObjectName("veioPanelTitle")
        self.collapse_button = QPushButton("−", self.header)
        self.collapse_button.setObjectName("veioPanelCollapse")
        self.close_button = QPushButton("×", self.header)
        self.close_button.setObjectName("veioPanelClose")
        self.close_button.setVisible(spec.closable)
        header_layout = QHBoxLayout(self.header)
        header_layout.setContentsMargins(8, 4, 8, 4)
        header_layout.addWidget(self.title_label, 1)
        if spec.collapsible:
            header_layout.addWidget(self.collapse_button)
        if spec.closable:
            header_layout.addWidget(self.close_button)
        self.body = QWidget(self)
        self.body.setObjectName("veioPanelBody")
        body_layout = QVBoxLayout(self.body)
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.addWidget(content)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.header)
        layout.addWidget(self.body, 1)
        self._collapsed = False
        self.collapse_button.clicked.connect(lambda: self.set_collapsed(not self._collapsed))
        self.close_button.clicked.connect(lambda: self.close_requested.emit(spec.panel_id))
        apply_accessibility_contract(
            self,
            AccessibilityContract(
                name=spec.title, description=spec.description,
                role="region", focusable=True,
            ),
        )

    def set_collapsed(self, collapsed: bool) -> None:
        if not self.spec.collapsible:
            return
        value = bool(collapsed)
        if value == self._collapsed:
            return
        self._collapsed = value
        self.body.setVisible(not value)
        self.collapse_button.setText("+" if value else "−")
        self.setProperty("collapsed", value)
        self.collapse_requested.emit(self.spec.panel_id, value)

    def collapsed(self) -> bool:
        return self._collapsed


@dataclass(frozen=True, slots=True)
class PanelLayoutEntry:
    panel_id: str
    placement: PanelPlacement
    visible: bool
    collapsed: bool = False
    size: int = 280


@dataclass(frozen=True, slots=True)
class PanelLayoutState:
    entries: tuple[PanelLayoutEntry, ...] = ()
    splitter_sizes: Mapping[str, tuple[int, ...]] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "entries", tuple(self.entries))
        object.__setattr__(
            self, "splitter_sizes",
            MappingProxyType({
                str(key): tuple(max(0, int(x)) for x in value)
                for key, value in dict(self.splitter_sizes or {}).items()
            }),
        )


class PanelLayoutStore:
    """Thread-safe panel layout state adapter."""

    def __init__(self) -> None:
        self._states: dict[str, PanelLayoutState] = {}
        self._lock = RLock()

    def save(self, workspace_id: str, state: PanelLayoutState) -> None:
        if not isinstance(state, PanelLayoutState):
            raise TypeError("save expects PanelLayoutState")
        with self._lock:
            self._states[str(workspace_id)] = state

    def load(self, workspace_id: str) -> PanelLayoutState | None:
        with self._lock:
            return self._states.get(str(workspace_id))

    def remove(self, workspace_id: str) -> bool:
        with self._lock:
            return self._states.pop(str(workspace_id), None) is not None


class PanelManager(QWidget):
    """Hosts multiple panels in left/right/top/bottom splitters and floating windows."""

    panel_opened = Signal(str)
    panel_closed = Signal(str)
    panel_changed = Signal(str)
    panel_failed = Signal(str, str)

    def __init__(
        self, registry: PanelRegistry, parent=None, *,
        workspace_id: str = "main", store: PanelLayoutStore | None = None,
        content: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.registry = registry
        self.workspace_id = str(workspace_id)
        self.store = store or PanelLayoutStore()
        self._frames: dict[str, PanelFrame] = {}
        self._placements: dict[str, PanelPlacement] = {}
        self._visible: set[str] = set()
        self._floating: dict[str, QWidget] = {}
        self._sizes: dict[str, int] = {}
        self._zones: dict[str, QSplitter] = {}
        self.center = content or QWidget(self)
        self._build_layout()
        self._restore()

    def _build_layout(self) -> None:
        self.left_zone = QSplitter(Qt.Orientation.Vertical, self)
        self.right_zone = QSplitter(Qt.Orientation.Vertical, self)
        self.top_zone = QSplitter(Qt.Orientation.Horizontal, self)
        self.bottom_zone = QSplitter(Qt.Orientation.Horizontal, self)
        self._zones = {
            PanelPlacement.LEFT.value: self.left_zone,
            PanelPlacement.RIGHT.value: self.right_zone,
            PanelPlacement.TOP.value: self.top_zone,
            PanelPlacement.BOTTOM.value: self.bottom_zone,
        }
        self.middle = QSplitter(Qt.Orientation.Horizontal, self)
        self.middle.addWidget(self.left_zone)
        self.middle.addWidget(self.center)
        self.middle.addWidget(self.right_zone)
        self.middle.setStretchFactor(1, 1)
        self.outer = QSplitter(Qt.Orientation.Vertical, self)
        self.outer.addWidget(self.top_zone)
        self.outer.addWidget(self.middle)
        self.outer.addWidget(self.bottom_zone)
        self.outer.setStretchFactor(1, 1)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.outer)

    def open(self, panel_id: str) -> PanelFrame:
        key = str(panel_id)
        spec = self.registry.get(key)
        frame = self._frames.get(key)
        if frame is None:
            try:
                content = spec.factory()
                if not isinstance(content, QWidget):
                    raise TypeError("panel factory must return QWidget")
                frame = PanelFrame(spec, content, self)
                frame.setMinimumSize(*spec.minimum_size)
                frame.close_requested.connect(self.close)
                frame.collapse_requested.connect(self._on_collapse)
                self._frames[key] = frame
                self._placements[key] = spec.placement
                self._sizes[key] = spec.default_size
            except Exception as error:
                self.panel_failed.emit(key, type(error).__name__ + ": " + str(error))
                raise
        placement = self._placements.get(key, spec.placement)
        self._attach(frame, placement)
        frame.show()
        if placement is PanelPlacement.FLOATING:
            floating = self._floating.get(key)
            if floating is None:
                floating = QWidget(None, Qt.WindowType.Window)
                floating.setWindowTitle(spec.title)
                floating.setObjectName("veioFloatingPanel_" + key)
                floating_layout = QVBoxLayout(floating)
                floating_layout.addWidget(frame)
                self._floating[key] = floating
            floating.show()
            floating.raise_()
        self._visible.add(key)
        self.panel_opened.emit(key)
        self._save()
        return frame

    def close(self, panel_id: str) -> bool:
        key = str(panel_id)
        if key not in self._visible:
            return False
        spec = self.registry.get(key)
        if not spec.closable:
            return False
        frame = self._frames[key]
        frame.hide()
        floating = self._floating.get(key)
        if floating is not None:
            floating.hide()
        self._visible.discard(key)
        self.panel_closed.emit(key)
        self._save()
        return True

    def toggle(self, panel_id: str) -> PanelFrame | None:
        key = str(panel_id)
        if key in self._visible:
            self.close(key)
            return self._frames.get(key)
        return self.open(key)

    def remove(self, panel_id: str) -> bool:
        key = str(panel_id)
        frame = self._frames.get(key)
        if frame is None:
            return False
        if key in self._visible:
            self.close(key)
        self._frames.pop(key, None)
        self._visible.discard(key)
        self._remove_from_zone(frame)
        floating = self._floating.pop(key, None)
        if floating is not None:
            floating.close()
            floating.deleteLater()
        frame.deleteLater()
        self._placements.pop(key, None)
        self._sizes.pop(key, None)
        self._save()
        return True

    def set_placement(self, panel_id: str, placement: PanelPlacement | str) -> None:
        key = str(panel_id)
        spec = self.registry.get(key)
        target = PanelPlacement(placement)
        frame = self._frames.get(key)
        self._placements[key] = target
        if frame is not None and key in self._visible:
            self._remove_from_zone(frame)
            self._attach(frame, target)
            if target is PanelPlacement.FLOATING:
                floating = self._floating.get(key)
                if floating is None:
                    floating = QWidget(None, Qt.WindowType.Window)
                    floating.setWindowTitle(spec.title)
                    floating_layout = QVBoxLayout(floating)
                    floating_layout.addWidget(frame)
                    self._floating[key] = floating
                floating.show()
            else:
                floating = self._floating.get(key)
                if floating is not None:
                    floating.hide()
        self.panel_changed.emit(key)
        self._save()

    def set_collapsed(self, panel_id: str, collapsed: bool) -> None:
        frame = self._frames.get(str(panel_id))
        if frame is not None:
            frame.set_collapsed(collapsed)
            self._save()

    def resize_panel(self, panel_id: str, size: int) -> None:
        key = str(panel_id)
        if key not in self._frames:
            raise KeyError(key)
        value = max(80, min(1600, int(size)))
        self._sizes[key] = value
        self._apply_sizes(self._placements[key])
        self._save()

    def get(self, panel_id: str) -> PanelFrame | None:
        return self._frames.get(str(panel_id))

    def is_open(self, panel_id: str) -> bool:
        return str(panel_id) in self._visible

    def snapshot(self) -> PanelLayoutState:
        entries_list = []
        for key, frame in self._frames.items():
            try:
                default_placement = self.registry.get(key).placement
            except KeyError:
                default_placement = PanelPlacement.RIGHT
            entries_list.append(PanelLayoutEntry(
                key, self._placements.get(key, default_placement),
                key in self._visible, frame.collapsed(), self._sizes.get(key, 280),
            ))
        entries = tuple(entries_list)
        sizes = {
            key: tuple(zone.sizes())
            for key, zone in self._zones.items()
        }
        return PanelLayoutState(entries, sizes)

    def restore(self, state: PanelLayoutState) -> None:
        for entry in state.entries:
            try:
                self.registry.get(entry.panel_id)
            except KeyError:
                continue
            self._placements[entry.panel_id] = entry.placement
            self._sizes[entry.panel_id] = entry.size
            frame = self.open(entry.panel_id) if entry.visible else self._ensure_frame(entry.panel_id)
            frame.set_collapsed(entry.collapsed)
            if not entry.visible:
                frame.hide()
                self._visible.discard(entry.panel_id)
        for key, values in state.splitter_sizes.items():
            if key in self._zones:
                self._zones[key].setSizes(list(values))
        self._save()

    def close_all(self) -> int:
        keys = tuple(self._visible)
        return sum(1 for key in keys if self.close(key))

    def _ensure_frame(self, key: str) -> PanelFrame:
        existing = self._frames.get(key)
        if existing is not None:
            return existing
        spec = self.registry.get(key)
        content = spec.factory()
        if not isinstance(content, QWidget):
            raise TypeError("panel factory must return QWidget")
        frame = PanelFrame(spec, content, self)
        frame.setMinimumSize(*spec.minimum_size)
        frame.close_requested.connect(self.close)
        frame.collapse_requested.connect(self._on_collapse)
        self._frames[key] = frame
        self._placements[key] = spec.placement
        self._sizes[key] = spec.default_size
        self._attach(frame, self._placements[key])
        frame.hide()
        return frame

    def _attach(self, frame: PanelFrame, placement: PanelPlacement) -> None:
        if placement is PanelPlacement.FLOATING:
            self._remove_from_zone(frame)
            return
        zone = self._zones[placement.value]
        if zone.indexOf(frame) < 0:
            zone.addWidget(frame)
        self._apply_sizes(placement)

    def _remove_from_zone(self, frame: PanelFrame) -> None:
        for zone in self._zones.values():
            index = zone.indexOf(frame)
            if index >= 0:
                zone.widget(index).setParent(None)

    def _apply_sizes(self, placement: PanelPlacement) -> None:
        if placement is PanelPlacement.FLOATING:
            return
        zone = self._zones[placement.value]
        sizes = [
            self._sizes.get(
                next((key for key, frame in self._frames.items() if frame is zone.widget(index)), ""),
                280,
            )
            for index in range(zone.count())
        ]
        if sizes:
            zone.setSizes(sizes)

    def _on_collapse(self, panel_id: str, collapsed: bool) -> None:
        frame = self._frames.get(str(panel_id))
        if frame is not None:
            frame.setProperty("collapsed", bool(collapsed))
            self._save()

    def _restore(self) -> None:
        state = self.store.load(self.workspace_id)
        if state is not None:
            self.restore(state)
            return
        for spec in self.registry.list():
            if spec.default_visible:
                self.open(spec.panel_id)

    def _save(self) -> None:
        self.store.save(self.workspace_id, self.snapshot())


__all__ = [
    "PanelError", "PanelFrame", "PanelLayoutEntry", "PanelLayoutState",
    "PanelLayoutStore", "PanelManager", "PanelPlacement", "PanelRegistry",
    "PanelSpec",
]
