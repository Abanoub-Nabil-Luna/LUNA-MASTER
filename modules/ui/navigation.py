"""Route registry, navigation history and desktop page navigation widgets."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from types import MappingProxyType
from typing import Any, Callable, Iterable, Mapping

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QStackedWidget, QToolButton, QVBoxLayout, QWidget,
)

from .accessibility import AccessibilityContract, apply_accessibility_contract


class NavigationError(RuntimeError):
    """Base error for route and page transitions."""


class UnknownRouteError(NavigationError):
    """Requested route does not exist."""


class RouteBlockedError(NavigationError):
    """A route is hidden, disabled or rejected by a navigation guard."""


class PageCachePolicy(str, Enum):
    KEEP = "keep"
    RECREATE = "recreate"
    SINGLETON = "singleton"


@dataclass(frozen=True, slots=True)
class RouteSpec:
    route_id: str
    title: str
    factory: Callable[[], QWidget] = field(compare=False, repr=False)
    description: str = ""
    parent_id: str = ""
    icon: str = ""
    keywords: tuple[str, ...] = ()
    permission: str = ""
    visible: bool = True
    enabled: bool = True
    cache_policy: PageCachePolicy = PageCachePolicy.KEEP
    metadata: Mapping[str, Any] = field(default_factory=dict, compare=False)

    def __post_init__(self) -> None:
        route_id = str(self.route_id or "").strip()
        if not route_id or len(route_id) > 120:
            raise ValueError("route id must contain 1..120 characters")
        if not str(self.title or "").strip():
            raise ValueError("route title is required")
        if not callable(self.factory):
            raise TypeError("route factory must be callable")
        object.__setattr__(self, "route_id", route_id)
        object.__setattr__(self, "title", str(self.title).strip())
        object.__setattr__(self, "parent_id", str(self.parent_id or "").strip())
        object.__setattr__(self, "description", str(self.description or "").strip())
        object.__setattr__(self, "keywords", tuple(str(x).strip() for x in self.keywords if str(x).strip()))
        object.__setattr__(self, "cache_policy", PageCachePolicy(self.cache_policy))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata or {})))


class NavigationRegistry:
    """Validates stable route IDs, hierarchy and searchable page metadata."""

    def __init__(self) -> None:
        self._routes: dict[str, RouteSpec] = {}
        self._revision = 0

    @property
    def revision(self) -> int:
        return self._revision

    def register(self, route: RouteSpec, *, replace_existing: bool = False) -> RouteSpec:
        return self.register_many((route,), replace_existing=replace_existing)[0]

    def register_many(
        self, routes: Iterable[RouteSpec], *, replace_existing: bool = False,
    ) -> tuple[RouteSpec, ...]:
        batch = tuple(routes)
        ids = [item.route_id for item in batch]
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate route IDs in batch")
        collisions = set(ids).intersection(self._routes)
        if collisions and not replace_existing:
            raise ValueError("routes already registered: " + ", ".join(sorted(collisions)))
        candidate = dict(self._routes)
        candidate.update((item.route_id, item) for item in batch)
        for item in candidate.values():
            if item.parent_id and item.parent_id not in candidate:
                raise ValueError(f"unknown parent route: {item.parent_id}")
        self._validate_acyclic(candidate)
        self._routes = candidate
        if batch:
            self._revision += 1
        return batch

    def unregister(self, route_id: str, *, cascade: bool = False) -> tuple[str, ...]:
        key = str(route_id)
        if key not in self._routes:
            return ()
        descendants = self.descendants(key)
        if descendants and not cascade:
            raise NavigationError("route has child routes")
        removed = (key, *descendants)
        for item in removed:
            self._routes.pop(item, None)
        self._revision += 1
        return removed

    def get(self, route_id: str) -> RouteSpec:
        try:
            return self._routes[str(route_id)]
        except KeyError as error:
            raise UnknownRouteError(str(route_id)) from error

    def update(self, route_id: str, **changes: Any) -> RouteSpec:
        current = self.get(route_id)
        if "route_id" in changes and changes["route_id"] != current.route_id:
            raise ValueError("route id is immutable")
        updated = RouteSpec(
            **{
                "route_id": current.route_id,
                "title": current.title,
                "factory": current.factory,
                "description": current.description,
                "parent_id": current.parent_id,
                "icon": current.icon,
                "keywords": current.keywords,
                "permission": current.permission,
                "visible": current.visible,
                "enabled": current.enabled,
                "cache_policy": current.cache_policy,
                "metadata": current.metadata,
                **changes,
            }
        )
        candidate = dict(self._routes)
        candidate[current.route_id] = updated
        self._validate_acyclic(candidate)
        if updated.parent_id and updated.parent_id not in candidate:
            raise ValueError(f"unknown parent route: {updated.parent_id}")
        self._routes = candidate
        self._revision += 1
        return updated

    def children(self, route_id: str) -> tuple[RouteSpec, ...]:
        key = str(route_id)
        return tuple(item for item in self._routes.values() if item.parent_id == key)

    def descendants(self, route_id: str) -> tuple[str, ...]:
        result: list[str] = []
        pending = [str(route_id)]
        while pending:
            parent = pending.pop()
            children = [item.route_id for item in self._routes.values() if item.parent_id == parent]
            result.extend(children)
            pending.extend(children)
        return tuple(result)

    def breadcrumbs(self, route_id: str) -> tuple[RouteSpec, ...]:
        current = self.get(route_id)
        path = [current]
        seen = {current.route_id}
        while current.parent_id:
            current = self.get(current.parent_id)
            if current.route_id in seen:
                raise NavigationError("route hierarchy contains a cycle")
            seen.add(current.route_id)
            path.append(current)
        return tuple(reversed(path))

    def search(self, query: str = "", *, visible_only: bool = True) -> list[RouteSpec]:
        needle = str(query or "").strip().casefold()
        routes = [item for item in self._routes.values() if not visible_only or item.visible]
        if needle:
            routes = [
                item for item in routes
                if needle in " ".join((
                    item.route_id, item.title, item.description,
                    " ".join(item.keywords),
                )).casefold()
            ]
        return sorted(routes, key=lambda item: (item.parent_id, item.title.casefold()))

    def snapshot(self) -> dict[str, Any]:
        return {
            "revision": self._revision,
            "routes": [
                {
                    "route_id": item.route_id,
                    "title": item.title,
                    "description": item.description,
                    "parent_id": item.parent_id,
                    "visible": item.visible,
                    "enabled": item.enabled,
                    "cache_policy": item.cache_policy.value,
                }
                for item in self.search(visible_only=False)
            ],
        }

    @staticmethod
    def _validate_acyclic(routes: Mapping[str, RouteSpec]) -> None:
        for route_id in routes:
            seen: set[str] = set()
            current = routes[route_id]
            while current.parent_id:
                if current.route_id in seen:
                    raise ValueError("route hierarchy cycle detected")
                seen.add(current.route_id)
                parent = routes.get(current.parent_id)
                if parent is None:
                    break
                current = parent


class NavigationHistory:
    """Bounded back/forward route history with duplicate-current suppression."""

    def __init__(self, max_entries: int = 80) -> None:
        self._max_entries = max(2, int(max_entries))
        self._entries: list[str] = []
        self._index = -1

    def push(self, route_id: str) -> None:
        key = str(route_id)
        if not key:
            raise ValueError("route id is required")
        if self.current == key:
            return
        del self._entries[self._index + 1:]
        self._entries.append(key)
        if len(self._entries) > self._max_entries:
            overflow = len(self._entries) - self._max_entries
            del self._entries[:overflow]
        self._index = len(self._entries) - 1

    def replace(self, route_id: str) -> None:
        key = str(route_id)
        if not key:
            raise ValueError("route id is required")
        if self._index < 0:
            self._entries.append(key)
            self._index = 0
        else:
            self._entries[self._index] = key

    @property
    def current(self) -> str | None:
        return self._entries[self._index] if self._index >= 0 else None

    @property
    def can_back(self) -> bool:
        return self._index > 0

    @property
    def can_forward(self) -> bool:
        return self._index >= 0 and self._index < len(self._entries) - 1

    def back(self) -> str | None:
        if not self.can_back:
            return None
        self._index -= 1
        return self.current

    def forward(self) -> str | None:
        if not self.can_forward:
            return None
        self._index += 1
        return self.current

    def snapshot(self) -> dict[str, Any]:
        return {
            "entries": list(self._entries),
            "index": self._index,
            "current": self.current,
            "can_back": self.can_back,
            "can_forward": self.can_forward,
        }

    def clear(self) -> None:
        self._entries.clear()
        self._index = -1


class PageCache:
    """Caches page widgets while respecting each route's cache policy."""

    def __init__(self) -> None:
        self._pages: dict[str, QWidget] = {}

    def get(self, route_id: str) -> QWidget | None:
        page = self._pages.get(str(route_id))
        if page is not None:
            try:
                page.objectName()
            except RuntimeError:
                self._pages.pop(str(route_id), None)
                return None
        return page

    def put(self, route_id: str, page: QWidget) -> None:
        key = str(route_id)
        if not isinstance(page, QWidget):
            raise TypeError("cached page must be QWidget")
        self._pages[key] = page

    def remove(self, route_id: str) -> QWidget | None:
        return self._pages.pop(str(route_id), None)

    def clear(self, *, delete: bool = False) -> int:
        pages = tuple(self._pages.values())
        self._pages.clear()
        for page in pages:
            page.setParent(None)
            if delete:
                page.deleteLater()
        return len(pages)

    def keys(self) -> tuple[str, ...]:
        return tuple(self._pages)


class NavigationController(QObject):
    """Connects a route registry to QStackedWidget and a guarded history."""

    route_changed = Signal(str, object)
    navigation_blocked = Signal(str, str)
    route_failed = Signal(str, str)
    history_changed = Signal(bool, bool)

    def __init__(
        self, registry: NavigationRegistry, stack: QStackedWidget,
        parent=None, *, guard: Callable[[str | None, str], bool] | None = None,
        permission_check: Callable[[RouteSpec], bool] | None = None,
        history_limit: int = 80,
    ) -> None:
        super().__init__(parent or stack)
        self.registry = registry
        self.stack = stack
        self.guard = guard or (lambda _current, _target: True)
        self.permission_check = permission_check or (lambda _route: True)
        self.history = NavigationHistory(history_limit)
        self.cache = PageCache()
        self._current_route: str | None = None
        self._navigating = False

    @property
    def current_route(self) -> str | None:
        return self._current_route

    def navigate(self, route_id: str, *, record: bool = True, force: bool = False) -> QWidget:
        key = str(route_id)
        route = self.registry.get(key)
        if not route.visible or not route.enabled:
            self.navigation_blocked.emit(key, "route disabled or hidden")
            raise RouteBlockedError(key)
        if not self.permission_check(route):
            self.navigation_blocked.emit(key, "permission denied")
            raise RouteBlockedError(key)
        if self._navigating:
            raise NavigationError("nested navigation is not allowed")
        if not force and not self.guard(self._current_route, key):
            self.navigation_blocked.emit(key, "navigation guard rejected transition")
            raise RouteBlockedError(key)
        self._navigating = True
        previous_route = self._current_route
        previous_page = self.stack.currentWidget()
        try:
            page = self._page_for(route)
            if self.stack.indexOf(page) < 0:
                self.stack.addWidget(page)
            self.stack.setCurrentWidget(page)
            if previous_page is not None and previous_page is not page and previous_route:
                previous_spec = self.registry.get(previous_route)
                if previous_spec.cache_policy is PageCachePolicy.RECREATE:
                    self.stack.removeWidget(previous_page)
                    previous_page.deleteLater()
            self._current_route = key
            if record:
                self.history.push(key)
            self.history_changed.emit(self.history.can_back, self.history.can_forward)
            self.route_changed.emit(key, page)
            return page
        except Exception as error:
            self.route_failed.emit(key, type(error).__name__ + ": " + str(error))
            raise
        finally:
            self._navigating = False

    def back(self) -> QWidget | None:
        target = self.history.back()
        if target is None:
            return None
        try:
            page = self.navigate(target, record=False)
        except Exception:
            self.history.forward()
            raise
        return page

    def forward(self) -> QWidget | None:
        target = self.history.forward()
        if target is None:
            return None
        try:
            return self.navigate(target, record=False)
        except Exception:
            self.history.back()
            raise

    def replace_current(self, route_id: str) -> QWidget:
        page = self.navigate(route_id, record=False)
        self.history.replace(route_id)
        self.history_changed.emit(self.history.can_back, self.history.can_forward)
        return page

    def refresh(self) -> QWidget | None:
        if self._current_route is None:
            return None
        route = self.registry.get(self._current_route)
        old = self.cache.remove(route.route_id)
        if old is not None:
            self.stack.removeWidget(old)
            old.deleteLater()
        return self.navigate(route.route_id, record=False, force=True)

    def evict(self, route_id: str) -> bool:
        key = str(route_id)
        route = self.registry.get(key)
        if key == self._current_route or route.cache_policy is PageCachePolicy.SINGLETON:
            return False
        page = self.cache.remove(key)
        if page is None:
            return False
        self.stack.removeWidget(page)
        page.deleteLater()
        return True

    def clear(self) -> None:
        current = self._current_route
        for key in self.cache.keys():
            if key != current:
                self.evict(key)
        self.history.clear()
        if current:
            self.history.push(current)
        self.history_changed.emit(False, False)

    def _page_for(self, route: RouteSpec) -> QWidget:
        if route.cache_policy is not PageCachePolicy.RECREATE:
            cached = self.cache.get(route.route_id)
            if cached is not None:
                return cached
        page = route.factory()
        if not isinstance(page, QWidget):
            raise TypeError(f"route factory {route.route_id} did not return QWidget")
        page.setProperty("veioRouteId", route.route_id)
        page.setObjectName(page.objectName() or "page_" + route.route_id.replace(".", "_"))
        if route.cache_policy is not PageCachePolicy.RECREATE:
            self.cache.put(route.route_id, page)
        return page


class NavigationRailItem(QToolButton):
    """Navigation item with explicit active and notification states."""

    activated = Signal(str)

    def __init__(
        self, route_id: str, title: str, parent: QWidget | None = None, *,
        icon_text: str = "", description: str = "",
    ) -> None:
        super().__init__(parent)
        self.route_id = str(route_id)
        self.setObjectName("veioNavigationRailItem")
        self.setText(str(title))
        self.setText(f"{icon_text}  {title}" if icon_text else str(title))
        self.setCheckable(True)
        self.setAutoRaise(True)
        self.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.clicked.connect(lambda _checked=False: self.activated.emit(self.route_id))
        apply_accessibility_contract(
            self,
            AccessibilityContract(
                name=str(title), description=description or str(title),
                role="navigation", focusable=True,
            ),
        )

    def set_active(self, active: bool) -> None:
        self.setChecked(bool(active))
        self.setProperty("active", bool(active))
        self.style().unpolish(self)
        self.style().polish(self)

    def set_count(self, count: int | None) -> None:
        value = "" if count is None or int(count) <= 0 else str(min(999, int(count)))
        self.setProperty("count", value)
        self.setAccessibleDescription(
            self.accessibleName() + (f": {value} إشعارات" if value else "")
        )


class BreadcrumbBar(QWidget):
    """Clickable hierarchy path generated from the route registry."""

    route_requested = Signal(str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("veioBreadcrumbBar")
        self._layout = QHBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(4)
        self._routes: tuple[RouteSpec, ...] = ()
        apply_accessibility_contract(
            self,
            AccessibilityContract(name="مسار الصفحة", description="التنقل إلى الصفحات السابقة", role="navigation"),
        )

    def set_path(self, routes: Iterable[RouteSpec]) -> None:
        self._routes = tuple(routes)
        while self._layout.count():
            item = self._layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        for index, route in enumerate(self._routes):
            if index:
                separator = QLabel("›", self)
                separator.setObjectName("veioBreadcrumbSeparator")
                self._layout.addWidget(separator)
            button = QToolButton(self)
            button.setObjectName("veioBreadcrumbItem")
            button.setText(route.title)
            button.setEnabled(index < len(self._routes) - 1)
            button.setProperty("current", index == len(self._routes) - 1)
            button.clicked.connect(lambda _checked=False, key=route.route_id: self.route_requested.emit(key))
            apply_accessibility_contract(
                button,
                AccessibilityContract(
                    name=route.title,
                    description=route.description or route.title,
                    role="navigation",
                    focusable=button.isEnabled(),
                ),
            )
            self._layout.addWidget(button)
        self._layout.addStretch(1)

    def route_ids(self) -> tuple[str, ...]:
        return tuple(item.route_id for item in self._routes)


class NavigationGroup(QFrame):
    """Collapsible navigation section that preserves child item ownership."""

    expanded_changed = Signal(bool)

    def __init__(
        self, title: str, parent: QWidget | None = None, *,
        expanded: bool = True,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("veioNavigationGroup")
        self.header = QToolButton(self)
        self.header.setObjectName("veioNavigationGroupHeader")
        self.header.setText(str(title))
        self.header.setCheckable(True)
        self.header.setChecked(bool(expanded))
        self.header.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.header.setArrowType(Qt.ArrowType.DownArrow if expanded else Qt.ArrowType.RightArrow)
        self.header.toggled.connect(self.set_expanded)
        self.body = QWidget(self)
        self.body.setObjectName("veioNavigationGroupBody")
        self.body_layout = QVBoxLayout(self.body)
        self.body_layout.setContentsMargins(0, 0, 0, 0)
        self.body_layout.setSpacing(2)
        self.body.setVisible(bool(expanded))
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        layout.addWidget(self.header)
        layout.addWidget(self.body)
        apply_accessibility_contract(
            self,
            AccessibilityContract(name=title, description="مجموعة عناصر التنقل", role="group"),
        )

    def add_item(self, widget: QWidget) -> None:
        self.body_layout.addWidget(widget)

    def set_expanded(self, expanded: bool) -> None:
        value = bool(expanded)
        self.header.blockSignals(True)
        self.header.setChecked(value)
        self.header.blockSignals(False)
        self.body.setVisible(value)
        self.header.setArrowType(Qt.ArrowType.DownArrow if value else Qt.ArrowType.RightArrow)
        self.expanded_changed.emit(value)

    def expanded(self) -> bool:
        return self.header.isChecked()


__all__ = [
    "BreadcrumbBar", "NavigationController", "NavigationError",
    "NavigationGroup", "NavigationHistory", "NavigationRailItem",
    "NavigationRegistry", "PageCache", "PageCachePolicy", "RouteBlockedError",
    "RouteSpec", "UnknownRouteError",
]
