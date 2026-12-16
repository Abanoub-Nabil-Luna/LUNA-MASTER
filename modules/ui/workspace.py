"""Reusable workspace shell, tabs, sidebar and layout-state controls."""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from threading import RLock
from types import MappingProxyType
from typing import Any, Callable, Iterable, Mapping, Sequence

from PySide6.QtCore import Qt, Signal, QObject
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QSplitter, QStackedWidget, QTabBar,
    QVBoxLayout, QWidget,
)

from .accessibility import AccessibilityContract, apply_accessibility_contract
from .controls import IconActionButton, StatusBadge
from .navigation import (
    BreadcrumbBar, NavigationController, NavigationGroup, NavigationRailItem,
    NavigationRegistry, RouteSpec,
)


class WorkspaceError(RuntimeError):
    """Base error for workspace shell and tab operations."""


@dataclass(frozen=True, slots=True)
class WorkspaceTab:
    tab_id: str
    title: str
    closable: bool = True
    pinned: bool = False
    dirty: bool = False
    icon_text: str = ""
    metadata: Mapping[str, Any] = field(default_factory=dict, compare=False)

    def __post_init__(self) -> None:
        key = str(self.tab_id or "").strip()
        if not key or not str(self.title or "").strip():
            raise ValueError("workspace tab id and title are required")
        object.__setattr__(self, "tab_id", key)
        object.__setattr__(self, "title", str(self.title).strip())
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata or {})))


class WorkspaceTabModel(QObject):
    """State model for pinned, dirty and closable workspace tabs."""

    changed = Signal()
    selected_changed = Signal(str)
    close_rejected = Signal(str, str)

    def __init__(
        self, parent=None, *,
        can_close_dirty: Callable[[WorkspaceTab], bool] | None = None,
        max_tabs: int = 24,
    ) -> None:
        super().__init__(parent)
        self._tabs: list[WorkspaceTab] = []
        self._selected = ""
        self._max_tabs = max(1, int(max_tabs))
        self.can_close_dirty = can_close_dirty or (lambda _tab: False)
        self._lock = RLock()

    @property
    def selected_id(self) -> str:
        return self._selected

    def tabs(self) -> tuple[WorkspaceTab, ...]:
        with self._lock:
            return tuple(self._tabs)

    def get(self, tab_id: str) -> WorkspaceTab | None:
        key = str(tab_id)
        with self._lock:
            return next((item for item in self._tabs if item.tab_id == key), None)

    def open(self, tab: WorkspaceTab, *, select: bool = True) -> WorkspaceTab:
        if not isinstance(tab, WorkspaceTab):
            raise TypeError("open expects WorkspaceTab")
        with self._lock:
            existing = next((item for item in self._tabs if item.tab_id == tab.tab_id), None)
            if existing is not None:
                self._tabs.remove(existing)
                self._insert_tab_locked(tab)
            else:
                if len(self._tabs) >= self._max_tabs:
                    candidate = next((item for item in self._tabs if item.closable and not item.pinned and not item.dirty), None)
                    if candidate is None:
                        raise WorkspaceError("workspace tab limit reached")
                    self._tabs.remove(candidate)
                self._insert_tab_locked(tab)
            if select:
                self._selected = tab.tab_id
        self.changed.emit()
        if select:
            self.selected_changed.emit(tab.tab_id)
        return tab

    def select(self, tab_id: str) -> bool:
        key = str(tab_id)
        with self._lock:
            if not any(item.tab_id == key for item in self._tabs):
                return False
            if self._selected == key:
                return True
            self._selected = key
        self.selected_changed.emit(key)
        self.changed.emit()
        return True

    def update(self, tab_id: str, **changes: Any) -> WorkspaceTab:
        current = self.get(tab_id)
        if current is None:
            raise KeyError(tab_id)
        if "tab_id" in changes and changes["tab_id"] != current.tab_id:
            raise ValueError("tab id is immutable")
        updated = replace(current, **changes)
        with self._lock:
            index = next(i for i, item in enumerate(self._tabs) if item.tab_id == current.tab_id)
            self._tabs.pop(index)
            self._insert_tab_locked(updated)
        self.changed.emit()
        return updated

    def close(self, tab_id: str, *, force: bool = False) -> bool:
        key = str(tab_id)
        with self._lock:
            current = next((item for item in self._tabs if item.tab_id == key), None)
            if current is None:
                return False
            if not current.closable and not force:
                self.close_rejected.emit(key, "tab is not closable")
                return False
            if current.dirty and not force and not self.can_close_dirty(current):
                self.close_rejected.emit(key, "tab contains unsaved changes")
                return False
            index = self._tabs.index(current)
            self._tabs.remove(current)
            if self._selected == key:
                if self._tabs:
                    self._selected = self._tabs[min(index, len(self._tabs) - 1)].tab_id
                else:
                    self._selected = ""
            selected = self._selected
        self.changed.emit()
        if selected:
            self.selected_changed.emit(selected)
        return True

    def move(self, source: int, target: int) -> bool:
        with self._lock:
            if not (0 <= source < len(self._tabs) and 0 <= target < len(self._tabs)):
                return False
            tab = self._tabs[source]
            if tab.pinned:
                pinned_count = sum(item.pinned for item in self._tabs)
                target = min(target, max(0, pinned_count - 1))
            elif target < sum(item.pinned for item in self._tabs):
                target = sum(item.pinned for item in self._tabs)
            self._tabs.pop(source)
            self._tabs.insert(target, tab)
        self.changed.emit()
        return True

    def _insert_tab_locked(self, tab: WorkspaceTab) -> None:
        if tab.pinned:
            index = sum(item.pinned for item in self._tabs)
            self._tabs.insert(index, tab)
        else:
            self._tabs.append(tab)

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            tabs = tuple(self._tabs)
            selected = self._selected
        return {
            "selected_id": selected,
            "tabs": [
                {
                    "tab_id": item.tab_id, "title": item.title,
                    "closable": item.closable, "pinned": item.pinned,
                    "dirty": item.dirty, "icon_text": item.icon_text,
                }
                for item in tabs
            ],
        }


class WorkspaceTabBar(QWidget):
    """QTabBar view synchronized with WorkspaceTabModel."""

    tab_selected = Signal(str)
    tab_close_requested = Signal(str)
    tab_reordered = Signal(int, int)

    def __init__(self, model: WorkspaceTabModel, parent=None) -> None:
        super().__init__(parent)
        self.model = model
        self.setObjectName("veioWorkspaceTabBar")
        self.tabs = QTabBar(self)
        self.tabs.setObjectName("veioWorkspaceTabs")
        self.tabs.setMovable(True)
        self.tabs.setTabsClosable(True)
        self.tabs.setExpanding(False)
        self.tabs.currentChanged.connect(self._on_current_changed)
        self.tabs.tabCloseRequested.connect(self._on_close_requested)
        self.tabs.tabMoved.connect(self._on_moved)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.tabs)
        self.model.changed.connect(self.refresh)
        self.model.selected_changed.connect(self._select_id)
        self.refresh()
        apply_accessibility_contract(
            self,
            AccessibilityContract(name="تبويبات مساحة العمل", description="التنقل بين صفحات العمل المفتوحة", role="navigation"),
        )

    def refresh(self) -> None:
        selected = self.model.selected_id
        self.tabs.blockSignals(True)
        while self.tabs.count():
            self.tabs.removeTab(self.tabs.count() - 1)
        for item in self.model.tabs():
            label = ("● " if item.dirty else "") + (item.icon_text + " " if item.icon_text else "") + item.title
            index = self.tabs.addTab(label)
            self.tabs.setTabData(index, item.tab_id)
            self.tabs.setTabToolTip(index, item.title + (" — تغييرات غير محفوظة" if item.dirty else ""))
            self.tabs.setTabEnabled(index, True)
        selected_index = next(
            (i for i in range(self.tabs.count()) if self.tabs.tabData(i) == selected),
            -1,
        )
        if selected_index >= 0:
            self.tabs.setCurrentIndex(selected_index)
        self.tabs.blockSignals(False)


    def _select_id(self, tab_id: str) -> None:
        for index in range(self.tabs.count()):
            if self.tabs.tabData(index) == tab_id:
                self.tabs.setCurrentIndex(index)
                return

    def _on_current_changed(self, index: int) -> None:
        if index < 0:
            return
        key = self.tabs.tabData(index)
        if key:
            self.model.select(key)
            self.tab_selected.emit(str(key))

    def _on_close_requested(self, index: int) -> None:
        key = self.tabs.tabData(index)
        if key:
            self.tab_close_requested.emit(str(key))

    def _on_moved(self, source: int, target: int) -> None:
        self.model.move(source, target)
        self.tab_reordered.emit(source, target)


class WorkspaceHeader(QFrame):
    """Page heading with subtitle, breadcrumbs and caller-owned actions."""

    action_triggered = Signal(str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("veioWorkspaceHeader")
        self.title_label = QLabel("VEIO", self)
        self.title_label.setObjectName("veioWorkspaceTitle")
        self.subtitle_label = QLabel("", self)
        self.subtitle_label.setObjectName("veioWorkspaceSubtitle")
        self.subtitle_label.setWordWrap(True)
        self.breadcrumbs = BreadcrumbBar(self)
        text = QVBoxLayout()
        text.setContentsMargins(0, 0, 0, 0)
        text.setSpacing(3)
        text.addWidget(self.title_label)
        text.addWidget(self.subtitle_label)
        text.addWidget(self.breadcrumbs)
        self.action_host = QWidget(self)
        self.action_layout = QHBoxLayout(self.action_host)
        self.action_layout.setContentsMargins(0, 0, 0, 0)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(text, 1)
        layout.addWidget(self.action_host)
        apply_accessibility_contract(
            self,
            AccessibilityContract(name="رأس مساحة العمل", description="عنوان الصفحة ومسار التنقل وإجراءاتها", role="region"),
        )

    def set_page(self, title: str, subtitle: str = "", routes: Iterable[RouteSpec] = ()) -> None:
        self.title_label.setText(str(title))
        self.subtitle_label.setText(str(subtitle))
        self.subtitle_label.setVisible(bool(subtitle))
        self.breadcrumbs.set_path(routes)
        self.setAccessibleName(str(title))
        self.setAccessibleDescription(str(subtitle))

    def set_actions(self, actions: Sequence[tuple[str, QWidget]]) -> None:
        while self.action_layout.count():
            item = self.action_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.setParent(None)
        for action_id, widget in actions:
            widget.setProperty("workspaceActionId", str(action_id))
            self.action_layout.addWidget(widget)


class WorkspaceSidebar(QFrame):
    """Collapsible sidebar that groups navigation items by section."""

    route_requested = Signal(str)
    collapsed_changed = Signal(bool)

    def __init__(self, parent=None, *, collapsed: bool = False) -> None:
        super().__init__(parent)
        self.setObjectName("veioWorkspaceSidebar")
        self._groups: dict[str, NavigationGroup] = {}
        self._items: dict[str, NavigationRailItem] = {}
        self._collapsed = not bool(collapsed)
        self.toggle_button = IconActionButton("طي القائمة الجانبية", self, description="طي أو توسيع القائمة الجانبية")
        self.toggle_button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        self.toggle_button.setText("‹")
        self.toggle_button.clicked.connect(self.toggle)
        self.body = QWidget(self)
        self.body_layout = QVBoxLayout(self.body)
        self.body_layout.setContentsMargins(0, 0, 0, 0)
        self.body_layout.setSpacing(8)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.addWidget(self.toggle_button)
        layout.addWidget(self.body, 1)
        self.set_collapsed(collapsed)

    def add_route(
        self, section_id: str, section_title: str, route_id: str,
        title: str, description: str = "", icon_text: str = "",
    ) -> NavigationRailItem:
        key = str(section_id)
        group = self._groups.get(key)
        if group is None:
            group = NavigationGroup(section_title, self.body)
            self._groups[key] = group
            group.header.setVisible(not self._collapsed)
            self.body_layout.addWidget(group)
        item = NavigationRailItem(
            route_id, title, group.body,
            icon_text=icon_text, description=description,
        )
        item.activated.connect(self.route_requested)
        group.add_item(item)
        self._items[str(route_id)] = item
        item.setProperty("workspaceFullText", item.text())
        item.setProperty("workspaceIconText", icon_text or title[:1].upper())
        if self._collapsed:
            item.setText(str(item.property("workspaceIconText")))
            item.setToolTip(title)
            item.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        return item

    def set_active(self, route_id: str) -> None:
        key = str(route_id)
        for item_id, item in self._items.items():
            item.set_active(item_id == key)

    def set_collapsed(self, collapsed: bool) -> None:
        value = bool(collapsed)
        changed = value != self._collapsed
        self._collapsed = value
        self.body.setVisible(True)
        self.setFixedWidth(64 if value else 248)
        for group in self._groups.values():
            group.header.setVisible(not value)
        for route_id, item in self._items.items():
            item.setText(
                str(item.property("workspaceIconText")) if value
                else str(item.property("workspaceFullText"))
            )
            item.setToolTip(str(item.property("workspaceFullText")) if value else "")
            item.setToolButtonStyle(
                Qt.ToolButtonStyle.ToolButtonIconOnly if value
                else Qt.ToolButtonStyle.ToolButtonTextBesideIcon
            )
        self.toggle_button.setText("›" if value else "‹")
        self.toggle_button.setAccessibleName("توسيع القائمة الجانبية" if value else "طي القائمة الجانبية")
        if changed:
            self.collapsed_changed.emit(value)

    def toggle(self) -> None:
        self.set_collapsed(not self._collapsed)

    def collapsed(self) -> bool:
        return self._collapsed


class WorkspaceStatusBar(QFrame):
    """Status strip for application state, connectivity and contextual hints."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("veioWorkspaceStatusBar")
        self.status_badge = StatusBadge("جاهز", self, status="success")
        self.message_label = QLabel("", self)
        self.message_label.setObjectName("veioWorkspaceStatusMessage")
        self.context_label = QLabel("", self)
        self.context_label.setObjectName("veioWorkspaceStatusContext")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 4, 10, 4)
        layout.addWidget(self.status_badge)
        layout.addWidget(self.message_label, 1)
        layout.addWidget(self.context_label)
        apply_accessibility_contract(
            self,
            AccessibilityContract(name="شريط حالة التطبيق", description="حالة VEIO والرسائل السياقية", role="status"),
        )

    def set_status(self, status: str, label: str, message: str = "") -> None:
        self.status_badge.set_status(status, label)
        self.message_label.setText(str(message))
        self.setAccessibleDescription(" — ".join(x for x in (label, message) if x))

    def set_context(self, value: str) -> None:
        self.context_label.setText(str(value))


@dataclass(frozen=True, slots=True)
class WorkspaceLayoutState:
    sidebar_collapsed: bool = False
    sidebar_width: int = 248
    zoom: float = 1.0
    splitter_sizes: tuple[int, ...] = ()
    active_route: str = ""
    open_tabs: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "sidebar_width", max(64, min(480, int(self.sidebar_width))))
        object.__setattr__(self, "zoom", max(0.75, min(1.5, float(self.zoom))))
        object.__setattr__(self, "splitter_sizes", tuple(max(0, int(x)) for x in self.splitter_sizes))
        object.__setattr__(self, "open_tabs", tuple(str(x) for x in self.open_tabs))


class WorkspaceLayoutStore:
    """Thread-safe in-memory layout settings adapter."""

    def __init__(self) -> None:
        self._states: dict[str, WorkspaceLayoutState] = {}
        self._lock = RLock()

    def save(self, workspace_id: str, state: WorkspaceLayoutState) -> None:
        if not isinstance(state, WorkspaceLayoutState):
            raise TypeError("save expects WorkspaceLayoutState")
        with self._lock:
            self._states[str(workspace_id)] = state

    def load(self, workspace_id: str) -> WorkspaceLayoutState | None:
        with self._lock:
            return self._states.get(str(workspace_id))

    def remove(self, workspace_id: str) -> bool:
        with self._lock:
            return self._states.pop(str(workspace_id), None) is not None

    def snapshot(self) -> dict[str, dict[str, Any]]:
        with self._lock:
            states = dict(self._states)
        return {
            key: {
                "sidebar_collapsed": value.sidebar_collapsed,
                "sidebar_width": value.sidebar_width,
                "zoom": value.zoom,
                "splitter_sizes": list(value.splitter_sizes),
                "active_route": value.active_route,
                "open_tabs": list(value.open_tabs),
            }
            for key, value in states.items()
        }


class WorkspaceShell(QWidget):
    """Composable desktop workspace shell backed by the shared navigation registry."""

    route_changed = Signal(str)
    tab_close_requested = Signal(str)

    def __init__(
        self, registry: NavigationRegistry, parent=None, *,
        workspace_id: str = "main",
        layout_store: WorkspaceLayoutStore | None = None,
        navigation_guard=None,
        permission_check=None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("veioWorkspaceShell")
        self.workspace_id = str(workspace_id)
        self._workspace_zoom = 1.0
        self.layout_store = layout_store or WorkspaceLayoutStore()
        self.registry = registry
        self.stack = QStackedWidget(self)
        self.navigation = NavigationController(
            registry, self.stack, self,
            guard=navigation_guard, permission_check=permission_check,
        )
        self.tabs_model = WorkspaceTabModel(self)
        self.sidebar = WorkspaceSidebar(self)
        self.header = WorkspaceHeader(self)
        self.tab_bar = WorkspaceTabBar(self.tabs_model, self)
        self.status_bar = WorkspaceStatusBar(self)
        self.sidebar.route_requested.connect(self.open_route)
        self.header.breadcrumbs.route_requested.connect(self.open_route)
        self.navigation.route_changed.connect(self._on_route_changed)
        self.tab_bar.tab_selected.connect(self._on_tab_selected)
        self.tab_bar.tab_close_requested.connect(self._on_tab_close)
        self.tab_close_requested.connect(self._on_tab_close)
        self.splitter = QSplitter(Qt.Orientation.Horizontal, self)
        self.splitter.addWidget(self.sidebar)
        self.splitter.addWidget(self.stack)
        self.splitter.setStretchFactor(0, 0)
        self.splitter.setStretchFactor(1, 1)
        body = QWidget(self)
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.addWidget(self.splitter)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(8)
        layout.addWidget(self.header)
        layout.addWidget(self.tab_bar)
        layout.addWidget(body, 1)
        layout.addWidget(self.status_bar)
        self._build_sidebar()
        self._restore_layout()
        apply_accessibility_contract(
            self,
            AccessibilityContract(name="مساحة عمل VEIO", description="التنقل بين صفحات VEIO المفتوحة", role="application"),
        )

    def _build_sidebar(self) -> None:
        grouped: dict[str, list[RouteSpec]] = {}
        for route in self.registry.search(visible_only=True):
            grouped.setdefault(route.parent_id or "root", []).append(route)
        for group_id, routes in grouped.items():
            title = "مساحة العمل" if group_id == "root" else self.registry.get(group_id).title
            for route in routes:
                self.sidebar.add_route(
                    group_id, title, route.route_id, route.title,
                    route.description, route.icon,
                )

    def open_route(self, route_id: str) -> QWidget:
        route = self.registry.get(route_id)
        page = self.navigation.navigate(route_id)
        self.tabs_model.open(WorkspaceTab(
            route.route_id, route.title, closable=bool(route.metadata.get("closable", True)),
            pinned=bool(route.metadata.get("pinned", False)), icon_text=route.icon,
        ))
        self._save_layout()
        return page

    def _on_route_changed(self, route_id: str, _page: QWidget) -> None:
        route = self.registry.get(route_id)
        self.header.set_page(route.title, route.description, self.registry.breadcrumbs(route_id))
        self.sidebar.set_active(route_id)
        self.route_changed.emit(route_id)
        self._save_layout()

    def _on_tab_selected(self, route_id: str) -> None:
        if route_id != self.navigation.current_route:
            self.navigation.navigate(route_id)

    def _on_tab_close(self, route_id: str) -> None:
        tab = self.tabs_model.get(route_id)
        if tab is None:
            return
        was_current = route_id == self.navigation.current_route
        if not tab.closable or (tab.dirty and not self.tabs_model.can_close_dirty(tab)):
            self.tabs_model.close_rejected.emit(route_id, "tab cannot be closed")
            return
        if was_current and len(self.tabs_model.tabs()) <= 1:
            self.status_bar.set_status("warning", "تبويب مطلوب", "لا يمكن إغلاق آخر صفحة مفتوحة")
            return
        if was_current:
            target = next(
                (item.tab_id for item in reversed(self.tabs_model.tabs()) if item.tab_id != route_id),
                "",
            )
            if not target:
                return
            try:
                self.navigation.navigate(target, record=True)
            except Exception:
                return
        if not self.tabs_model.close(route_id, force=True):
            return
        self.navigation.evict(route_id)
        self._save_layout()

    def set_sidebar_collapsed(self, collapsed: bool) -> None:
        self.sidebar.set_collapsed(collapsed)
        self._save_layout()

    def set_status(self, status: str, label: str, message: str = "") -> None:
        self.status_bar.set_status(status, label, message)

    def set_context(self, value: str) -> None:
        self.status_bar.set_context(value)

    def save_layout(self) -> WorkspaceLayoutState:
        state = WorkspaceLayoutState(
            sidebar_collapsed=self.sidebar.collapsed(),
            sidebar_width=self.sidebar.width(),
            zoom=self._workspace_zoom,
            splitter_sizes=tuple(self.splitter.sizes()),
            active_route=self.navigation.current_route or "",
            open_tabs=tuple(item.tab_id for item in self.tabs_model.tabs()),
        )
        self.layout_store.save(self.workspace_id, state)
        return state

    def _restore_layout(self) -> None:
        state = self.layout_store.load(self.workspace_id)
        if state is None:
            return
        self.sidebar.set_collapsed(state.sidebar_collapsed)
        self.sidebar.setFixedWidth(state.sidebar_width)
        if state.splitter_sizes:
            self.splitter.setSizes(list(state.splitter_sizes))
        for route_id in state.open_tabs:
            try:
                self.open_route(route_id)
            except Exception:
                continue
        if state.active_route and state.active_route != self.navigation.current_route:
            try:
                self.open_route(state.active_route)
            except Exception:
                pass

    def _save_layout(self) -> None:
        self.save_layout()


class WorkspaceController(QObject):
    """Small coordinator for shell zoom, sidebar and persistent layout settings."""

    zoom_changed = Signal(float)

    def __init__(self, shell: WorkspaceShell, parent=None) -> None:
        super().__init__(parent or shell)
        self.shell = shell
        saved = shell.layout_store.load(shell.workspace_id)
        self._zoom = saved.zoom if saved is not None else 1.0
        self.set_zoom(self._zoom)

    @property
    def zoom(self) -> float:
        return self._zoom

    def set_zoom(self, value: float) -> float:
        self._zoom = max(0.75, min(1.5, float(value)))
        self.shell._workspace_zoom = self._zoom
        self.shell.setProperty("workspaceZoom", self._zoom)
        for widget in (self.shell, *self.shell.findChildren(QWidget)):
            base_font = widget.property("workspaceBaseFont")
            if base_font is None:
                base_font = widget.font()
                widget.setProperty("workspaceBaseFont", base_font)
            font = base_font
            if font.pointSizeF() > 0:
                font.setPointSizeF(max(6.0, base_font.pointSizeF() * self._zoom))
                widget.setFont(font)
        self.shell.style().unpolish(self.shell)
        self.shell.style().polish(self.shell)
        self.zoom_changed.emit(self._zoom)
        self.shell._save_layout()
        return self._zoom

    def zoom_in(self, step: float = 0.05) -> float:
        return self.set_zoom(self._zoom + abs(float(step)))

    def zoom_out(self, step: float = 0.05) -> float:
        return self.set_zoom(self._zoom - abs(float(step)))

    def reset_zoom(self) -> float:
        return self.set_zoom(1.0)

    def toggle_sidebar(self) -> bool:
        collapsed = not self.shell.sidebar.collapsed()
        self.shell.set_sidebar_collapsed(collapsed)
        return collapsed


__all__ = [
    "WorkspaceController", "WorkspaceError", "WorkspaceHeader",
    "WorkspaceLayoutState", "WorkspaceLayoutStore", "WorkspaceShell",
    "WorkspaceSidebar", "WorkspaceStatusBar", "WorkspaceTab",
    "WorkspaceTabBar", "WorkspaceTabModel",
]
