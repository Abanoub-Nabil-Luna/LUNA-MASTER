"""Offscreen tests for route registration, navigation and history."""
from __future__ import annotations

import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtWidgets import QApplication, QLabel, QStackedWidget, QWidget

from modules.ui.navigation import (
    BreadcrumbBar, NavigationController, NavigationError, NavigationGroup,
    NavigationHistory, NavigationRailItem, NavigationRegistry, PageCache,
    PageCachePolicy, RouteBlockedError, RouteSpec, UnknownRouteError,
)


@pytest.fixture(scope="module")
def app():
    instance = QApplication.instance() or QApplication([])
    yield instance


def page(label):
    widget = QWidget()
    widget.setLayout(__import__("PySide6.QtWidgets", fromlist=["QVBoxLayout"]).QVBoxLayout())
    widget.layout().addWidget(QLabel(label))
    return widget


def route(key, title=None, **kwargs):
    return RouteSpec(key, title or key.title(), lambda: page(key), **kwargs)


def test_route_spec_requires_stable_id_title_and_factory():
    with pytest.raises(ValueError):
        RouteSpec("", "Home", lambda: page("home"))
    with pytest.raises(ValueError):
        RouteSpec("home", " ", lambda: page("home"))
    with pytest.raises(TypeError):
        RouteSpec("home", "Home", None)


def test_registry_batch_registration_validates_parent_and_cycles():
    registry = NavigationRegistry()
    registry.register_many((
        route("home"),
        route("projects", parent_id="home"),
        route("files", parent_id="home"),
    ))
    assert [x.route_id for x in registry.children("home")] == ["projects", "files"]
    with pytest.raises(ValueError):
        registry.register(route("missing-parent", parent_id="missing"))
    with pytest.raises(ValueError):
        registry.register_many((
            route("cycle-a", parent_id="cycle-b"),
            route("cycle-b", parent_id="cycle-a"),
        ))


def test_registry_rejects_duplicates_and_preserves_previous_state():
    registry = NavigationRegistry()
    registry.register(route("home"))
    with pytest.raises(ValueError):
        registry.register_many((route("new"), route("home")))
    assert [x.route_id for x in registry.search()] == ["home"]


def test_registry_search_update_breadcrumbs_and_snapshot():
    registry = NavigationRegistry()
    registry.register_many((
        route("home", "الرئيسية"),
        route("workspace", "مساحة العمل", parent_id="home"),
        route("projects", "المشاريع", parent_id="workspace", keywords=("projects",)),
    ))
    assert [x.route_id for x in registry.search("projects")] == ["projects"]
    assert [x.route_id for x in registry.breadcrumbs("projects")] == ["home", "workspace", "projects"]
    registry.update("projects", enabled=False)
    assert registry.get("projects").enabled is False
    assert registry.snapshot()["revision"] == 2


def test_registry_cascade_removal_is_explicit():
    registry = NavigationRegistry()
    registry.register_many((route("root"), route("child", parent_id="root")))
    with pytest.raises(NavigationError):
        registry.unregister("root")
    assert registry.unregister("root", cascade=True) == ("root", "child")
    with pytest.raises(UnknownRouteError):
        registry.get("child")


def test_navigation_history_back_forward_and_branch_truncation():
    history = NavigationHistory(max_entries=4)
    history.push("home")
    history.push("projects")
    history.push("files")
    assert history.back() == "projects"
    assert history.can_forward
    history.push("settings")
    assert not history.can_forward
    assert history.snapshot()["entries"] == ["home", "projects", "settings"]


def test_navigation_history_is_bounded_and_suppresses_duplicate_current():
    history = NavigationHistory(max_entries=3)
    for key in ("a", "a", "b", "c", "d"):
        history.push(key)
    assert history.snapshot()["entries"] == ["b", "c", "d"]
    assert history.current == "d"


def test_navigation_history_replace_and_clear():
    history = NavigationHistory()
    history.replace("home")
    history.replace("projects")
    assert history.current == "projects"
    history.clear()
    assert history.current is None
    assert not history.can_back


def test_page_cache_checks_widget_types_and_clears():
    cache = PageCache()
    widget = QWidget()
    cache.put("home", widget)
    assert cache.get("home") is widget
    with pytest.raises(TypeError):
        cache.put("invalid", object())
    assert cache.clear() == 1
    assert cache.keys() == ()


def test_navigation_controller_routes_and_records_history(app):
    registry = NavigationRegistry()
    registry.register_many((route("home"), route("projects"), route("files")))
    stack = QStackedWidget()
    controller = NavigationController(registry, stack)
    changed = []
    controller.route_changed.connect(lambda key, _page: changed.append(key))
    home = controller.navigate("home")
    projects = controller.navigate("projects")
    assert stack.currentWidget() is projects
    assert controller.current_route == "projects"
    assert controller.history.can_back
    assert controller.back() is home
    assert controller.forward() is projects
    assert changed == ["home", "projects", "home", "projects"]


def test_navigation_controller_caches_keepalive_pages(app):
    calls = []
    registry = NavigationRegistry()
    registry.register(RouteSpec("home", "Home", lambda: calls.append("home") or QWidget()))
    registry.register(RouteSpec("projects", "Projects", lambda: QWidget()))
    stack = QStackedWidget()
    controller = NavigationController(registry, stack)
    first = controller.navigate("home")
    controller.navigate("projects")
    second = controller.navigate("home")
    assert first is second
    assert calls == ["home"]


def test_navigation_controller_recreates_ephemeral_pages_and_evicts_old_widget(app):
    registry = NavigationRegistry()
    registry.register(RouteSpec("transient", "Transient", lambda: QWidget(), cache_policy=PageCachePolicy.RECREATE))
    registry.register(route("home"))
    stack = QStackedWidget()
    controller = NavigationController(registry, stack)
    first = controller.navigate("transient")
    controller.navigate("home")
    second = controller.navigate("transient")
    assert first is not second
    assert stack.indexOf(first) == -1


def test_navigation_controller_enforces_visibility_permissions_and_guard(app):
    registry = NavigationRegistry()
    registry.register(route("home"))
    registry.register(RouteSpec("hidden", "Hidden", lambda: QWidget(), visible=False))
    registry.register(route("private"))
    stack = QStackedWidget()
    controller = NavigationController(
        registry, stack,
        guard=lambda current, target: target != "private",
        permission_check=lambda item: item.route_id != "private",
    )
    controller.navigate("home")
    with pytest.raises(RouteBlockedError):
        controller.navigate("hidden")
    with pytest.raises(RouteBlockedError):
        controller.navigate("private")
    assert controller.current_route == "home"


def test_navigation_controller_reports_factory_errors_without_changing_route(app):
    registry = NavigationRegistry()
    registry.register(route("home"))
    registry.register(RouteSpec("broken", "Broken", lambda: 1))
    stack = QStackedWidget()
    controller = NavigationController(registry, stack)
    controller.navigate("home")
    failures = []
    controller.route_failed.connect(lambda *args: failures.append(args))
    with pytest.raises(TypeError):
        controller.navigate("broken")
    assert controller.current_route == "home"
    assert failures[0][0] == "broken"


def test_navigation_controller_does_not_evict_current_or_singleton_page(app):
    registry = NavigationRegistry()
    registry.register(RouteSpec("home", "Home", lambda: QWidget(), cache_policy=PageCachePolicy.SINGLETON))
    registry.register(route("projects"))
    stack = QStackedWidget()
    controller = NavigationController(registry, stack)
    controller.navigate("home")
    assert controller.evict("home") is False
    controller.navigate("projects")
    assert controller.evict("home") is False


def test_navigation_rail_item_reports_route_and_active_state(app):
    item = NavigationRailItem("projects", "المشاريع", icon_text="▦")
    events = []
    item.activated.connect(events.append)
    item.click()
    item.set_active(True)
    item.set_count(4)
    assert events == ["projects"]
    assert item.isChecked()
    assert item.property("active") is True
    assert "4" in item.accessibleDescription()


def test_breadcrumb_bar_rebuilds_route_path_and_emits_clicks(app):
    registry = NavigationRegistry()
    registry.register_many((route("home", "الرئيسية"), route("projects", "المشاريع", parent_id="home")))
    bar = BreadcrumbBar()
    events = []
    bar.route_requested.connect(events.append)
    bar.set_path(registry.breadcrumbs("projects"))
    assert bar.route_ids() == ("home", "projects")
    buttons = [bar._layout.itemAt(i).widget() for i in range(bar._layout.count())]
    buttons[0].click()
    assert events == ["home"]


def test_navigation_group_adds_items_and_toggles_expansion(app):
    group = NavigationGroup("مساحة العمل", expanded=True)
    item = NavigationRailItem("home", "الرئيسية")
    group.add_item(item)
    changes = []
    group.expanded_changed.connect(changes.append)
    group.set_expanded(False)
    assert group.expanded() is False
    assert group.body.isHidden()
    assert changes == [False]
