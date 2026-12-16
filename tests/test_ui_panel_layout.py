"""Offscreen tests for panel registry and dockable panel manager."""
from __future__ import annotations

import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtWidgets import QApplication, QLabel, QWidget

from modules.ui.panel_layout import (
    PanelLayoutEntry, PanelLayoutState, PanelLayoutStore, PanelManager,
    PanelPlacement, PanelRegistry, PanelSpec,
)


@pytest.fixture(scope="module")
def app():
    instance = QApplication.instance() or QApplication([])
    yield instance


def make_registry():
    registry = PanelRegistry()
    registry.register(PanelSpec("files", "الملفات", lambda: QLabel("Files"), placement=PanelPlacement.LEFT))
    registry.register(PanelSpec("inspector", "الفاحص", lambda: QLabel("Inspector"), placement=PanelPlacement.RIGHT))
    registry.register(PanelSpec("activity", "النشاط", lambda: QLabel("Activity"), placement=PanelPlacement.BOTTOM, default_visible=True))
    registry.register(PanelSpec("locked", "مقفل", lambda: QWidget(), closable=False))
    return registry


def test_panel_spec_and_registry_validate_definitions():
    with pytest.raises(ValueError):
        PanelSpec("", "Title", lambda: QWidget())
    registry = PanelRegistry()
    spec = PanelSpec("files", "Files", lambda: QWidget())
    registry.register(spec)
    with pytest.raises(ValueError):
        registry.register(spec)
    assert registry.get("files") is spec
    assert registry.unregister("files") is True
    assert registry.unregister("files") is False


def test_panel_layout_store_isolates_workspace_state():
    store = PanelLayoutStore()
    state = PanelLayoutState((PanelLayoutEntry("files", PanelPlacement.LEFT, True),))
    store.save("main", state)
    assert store.load("main") is state
    assert store.remove("main") is True
    assert store.remove("main") is False


def test_panel_manager_opens_closes_and_toggles_panels(app):
    manager = PanelManager(make_registry())
    opened, closed = [], []
    manager.panel_opened.connect(opened.append)
    manager.panel_closed.connect(closed.append)
    frame = manager.open("files")
    assert manager.is_open("files")
    assert manager.left_zone.indexOf(frame) >= 0
    assert manager.close("files") is True
    assert not manager.is_open("files")
    assert manager.toggle("files") is not None
    assert opened == ["files", "files"]
    assert closed == ["files"]


def test_panel_manager_initializes_default_visible_panels(app):
    manager = PanelManager(make_registry())
    assert manager.is_open("activity")
    assert manager.get("activity") is not None


def test_panel_manager_supports_collapsing_and_resizing(app):
    manager = PanelManager(make_registry())
    frame = manager.open("inspector")
    frame.set_collapsed(True)
    assert frame.collapsed()
    manager.resize_panel("inspector", 420)
    assert manager.snapshot().entries[0].size == 420 or any(
        entry.panel_id == "inspector" and entry.size == 420
        for entry in manager.snapshot().entries
    )


def test_panel_manager_moves_panels_between_dock_zones_and_floating(app):
    manager = PanelManager(make_registry())
    frame = manager.open("files")
    manager.set_placement("files", PanelPlacement.RIGHT)
    assert manager.right_zone.indexOf(frame) >= 0
    manager.set_placement("files", PanelPlacement.FLOATING)
    assert "files" in manager._floating
    assert manager._floating["files"].isVisible()
    manager.set_placement("files", PanelPlacement.TOP)
    assert manager.top_zone.indexOf(frame) >= 0
    assert manager._floating["files"].isHidden()


def test_panel_manager_rejects_close_for_nonclosable_panels(app):
    manager = PanelManager(make_registry())
    manager.open("locked")
    assert manager.close("locked") is False
    assert manager.is_open("locked")
    assert manager.remove("locked") is True
    assert manager.get("locked") is None


def test_panel_manager_removes_floating_panel_resources(app):
    manager = PanelManager(make_registry())
    manager.open("files")
    manager.set_placement("files", PanelPlacement.FLOATING)
    floating = manager._floating["files"]
    assert manager.remove("files") is True
    assert floating.isHidden()
    assert manager.get("files") is None


def test_panel_manager_restores_visible_hidden_and_collapsed_panel_state(app):
    registry = make_registry()
    store = PanelLayoutStore()
    store.save("restore", PanelLayoutState((
        PanelLayoutEntry("files", PanelPlacement.LEFT, True, True, 360),
        PanelLayoutEntry("inspector", PanelPlacement.RIGHT, False, False, 280),
    )))
    manager = PanelManager(registry, workspace_id="restore", store=store)
    assert manager.is_open("files")
    assert manager.get("files").collapsed()
    assert not manager.is_open("inspector")
    assert manager.get("inspector") is not None


def test_panel_manager_close_all_returns_only_successful_closes(app):
    manager = PanelManager(make_registry())
    manager.open("files")
    manager.open("locked")
    assert manager.close_all() == 2
    assert manager.is_open("locked")
    assert not manager.is_open("files")
    assert not manager.is_open("activity")


def test_panel_manager_snapshot_contains_only_safe_layout_metadata(app):
    manager = PanelManager(make_registry())
    manager.open("files")
    snapshot = manager.snapshot()
    assert any(entry.panel_id == "files" for entry in snapshot.entries)
    assert "widget" not in repr(snapshot)
