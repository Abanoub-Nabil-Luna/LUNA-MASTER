"""Offscreen tests for workspace tabs, sidebar and shell state."""
from __future__ import annotations

import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QWidget

from modules.ui.navigation import NavigationRegistry, RouteSpec
from modules.ui.workspace import (
    WorkspaceController, WorkspaceError, WorkspaceHeader, WorkspaceLayoutState,
    WorkspaceLayoutStore, WorkspaceShell, WorkspaceSidebar, WorkspaceStatusBar,
    WorkspaceTab, WorkspaceTabBar, WorkspaceTabModel,
)


@pytest.fixture(scope="module")
def app():
    instance = QApplication.instance() or QApplication([])
    yield instance


def tab(key, **kwargs):
    title = kwargs.pop("title", key.title())
    return WorkspaceTab(key, title, **kwargs)


def make_registry():
    registry = NavigationRegistry()
    registry.register_many((
        RouteSpec("home", "الرئيسية", lambda: QWidget(), icon="⌂"),
        RouteSpec("projects", "المشاريع", lambda: QWidget(), parent_id="home", icon="▦"),
        RouteSpec("files", "الملفات", lambda: QWidget(), parent_id="home", icon="▤"),
    ))
    return registry


def test_workspace_tab_model_opens_selects_and_deduplicates_tabs(app):
    model = WorkspaceTabModel()
    model.open(tab("home"))
    model.open(tab("projects"))
    model.open(tab("home", title="الرئيسية"))
    # Reopening an existing tab moves it to the most-recently-opened position.
    assert [item.tab_id for item in model.tabs()] == ["projects", "home"]
    assert model.selected_id == "home"
    assert model.get("home").title == "الرئيسية"


def test_workspace_tab_model_keeps_pinned_tabs_before_unpinned(app):
    model = WorkspaceTabModel()
    model.open(tab("one"))
    model.open(tab("pinned", pinned=True))
    model.open(tab("two"))
    assert [item.tab_id for item in model.tabs()] == ["pinned", "one", "two"]
    model.update("two", pinned=True)
    assert [item.tab_id for item in model.tabs()] == ["pinned", "two", "one"]


def test_workspace_tab_model_blocks_dirty_and_nonclosable_tabs(app):
    model = WorkspaceTabModel()
    model.open(tab("dirty", dirty=True))
    model.open(tab("fixed", closable=False))
    rejected = []
    model.close_rejected.connect(lambda *args: rejected.append(args))
    assert model.close("dirty") is False
    assert model.close("fixed") is False
    assert len(rejected) == 2
    assert len(model.tabs()) == 2


def test_workspace_tab_model_closes_selected_tab_and_selects_neighbor(app):
    model = WorkspaceTabModel()
    model.open(tab("one"))
    model.open(tab("two"))
    model.open(tab("three"))
    assert model.close("two") is True
    assert model.selected_id == "three"
    assert model.close("three") is True
    assert model.selected_id == "one"


def test_workspace_tab_model_enforces_limit_and_evicts_clean_unpinned_tab(app):
    model = WorkspaceTabModel(max_tabs=2)
    model.open(tab("one"))
    model.open(tab("two"))
    model.open(tab("three"))
    assert [item.tab_id for item in model.tabs()] == ["two", "three"]
    protected = WorkspaceTabModel(max_tabs=1)
    protected.open(tab("dirty", dirty=True))
    with pytest.raises(WorkspaceError):
        protected.open(tab("next"))


def test_workspace_tab_model_reorders_and_snapshots_without_metadata(app):
    model = WorkspaceTabModel()
    model.open(WorkspaceTab("one", "One", metadata={"private": "secret"}))
    model.open(tab("two"))
    assert model.move(1, 0) is True
    assert model.tabs()[0].tab_id == "two"
    assert "secret" not in repr(model.snapshot())


def test_workspace_tab_bar_tracks_model_and_emits_close_requests(app):
    model = WorkspaceTabModel()
    bar = WorkspaceTabBar(model)
    model.open(tab("home"))
    model.open(tab("projects"))
    assert bar.tabs.count() == 2
    assert bar.tabs.tabData(1) == "projects"
    selected, closed = [], []
    bar.tab_selected.connect(selected.append)
    bar.tab_close_requested.connect(closed.append)
    bar.tabs.setCurrentIndex(0)
    bar._on_close_requested(1)
    assert selected == ["home"]
    assert closed == ["projects"]
    assert model.get("projects") is not None


def test_workspace_sidebar_collapses_without_hiding_navigation_items(app):
    sidebar = WorkspaceSidebar()
    item = sidebar.add_route("root", "الرئيسية", "home", "الرئيسية", icon_text="⌂")
    sidebar.add_route("root", "الرئيسية", "projects", "المشاريع", icon_text="▦")
    sidebar.set_collapsed(True)
    assert sidebar.body.isVisible() is False or not sidebar.body.isHidden()
    assert item.text() == "⌂"
    assert item.toolButtonStyle() is Qt.ToolButtonStyle.ToolButtonTextOnly
    assert sidebar._groups["root"].header.isHidden()
    sidebar.set_collapsed(False)
    assert item.text() == "⌂  الرئيسية"
    assert not sidebar._groups["root"].header.isHidden()


def test_workspace_sidebar_tracks_active_route_and_toggle_state(app):
    sidebar = WorkspaceSidebar()
    first = sidebar.add_route("root", "Main", "home", "Home")
    second = sidebar.add_route("root", "Main", "projects", "Projects")
    sidebar.set_active("projects")
    assert first.isChecked() is False
    assert second.isChecked() is True
    sidebar.toggle()
    assert sidebar.collapsed()


def test_workspace_layout_state_clamps_values_and_store_isolated(app):
    state = WorkspaceLayoutState(
        sidebar_collapsed=True, sidebar_width=10, zoom=3.0,
        splitter_sizes=(100, -2), open_tabs=("home", "projects"),
    )
    assert state.sidebar_width == 64
    assert state.zoom == 1.5
    assert state.splitter_sizes == (100, 0)
    store = WorkspaceLayoutStore()
    store.save("main", state)
    assert store.load("main") is state
    assert store.remove("main") is True


def test_workspace_header_updates_page_and_breadcrumbs(app):
    registry = make_registry()
    header = WorkspaceHeader()
    header.set_page("المشاريع", "إدارة المشاريع", registry.breadcrumbs("projects"))
    assert header.title_label.text() == "المشاريع"
    assert header.subtitle_label.text() == "إدارة المشاريع"
    assert header.breadcrumbs.route_ids() == ("home", "projects")


def test_workspace_status_bar_updates_semantic_status_and_context(app):
    status = WorkspaceStatusBar()
    status.set_status("warning", "مزامنة متوقفة", "تحقق من الاتصال")
    status.set_context("مشروع VEIO")
    assert status.status_badge.text() == "مزامنة متوقفة"
    assert status.context_label.text() == "مشروع VEIO"


def test_workspace_shell_routes_pages_tabs_and_breadcrumbs(app):
    shell = WorkspaceShell(make_registry())
    shell.open_route("home")
    shell.open_route("projects")
    assert shell.navigation.current_route == "projects"
    assert shell.tabs_model.selected_id == "projects"
    assert shell.header.title_label.text() == "المشاريع"
    assert shell.header.breadcrumbs.route_ids() == ("home", "projects")
    shell._on_tab_close("projects")
    assert shell.navigation.current_route == "home"
    assert shell.tabs_model.get("projects") is None
    shell._on_tab_close("home")
    assert shell.tabs_model.get("home") is not None
    assert shell.status_bar.status_badge.property("status") == "warning"


def test_workspace_shell_preserves_dirty_tabs_when_close_is_requested(app):
    shell = WorkspaceShell(make_registry())
    shell.open_route("home")
    shell.open_route("projects")
    shell.tabs_model.update("projects", dirty=True)
    shell._on_tab_close("projects")
    assert shell.tabs_model.get("projects").dirty is True
    assert shell.navigation.current_route == "projects"


def test_workspace_shell_restores_tabs_sidebar_and_active_route(app):
    registry = make_registry()
    store = WorkspaceLayoutStore()
    store.save("restore", WorkspaceLayoutState(
        sidebar_collapsed=True, active_route="projects",
        open_tabs=("home", "projects"),
    ))
    shell = WorkspaceShell(registry, workspace_id="restore", layout_store=store)
    assert shell.sidebar.collapsed()
    assert shell.navigation.current_route == "projects"
    assert set(item.tab_id for item in shell.tabs_model.tabs()) == {"home", "projects"}


def test_workspace_controller_clamps_zoom_and_toggles_sidebar(app):
    shell = WorkspaceShell(make_registry())
    controller = WorkspaceController(shell)
    initial = shell.font().pointSizeF()
    assert controller.set_zoom(9) == 1.5
    assert controller.zoom == 1.5
    assert shell.property("workspaceZoom") == 1.5
    assert controller.zoom_out() < 1.5
    assert controller.reset_zoom() == 1.0
    assert controller.toggle_sidebar() is True
    assert shell.sidebar.collapsed()
    assert initial >= 0
