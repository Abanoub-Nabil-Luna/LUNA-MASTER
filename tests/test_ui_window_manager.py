"""Offscreen tests for managed auxiliary window lifecycle."""
from __future__ import annotations

import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtWidgets import QApplication, QDialog, QWidget

from modules.ui.window_manager import (
    WindowLimitError, WindowManager, WindowPermissionError, WindowSpec,
    WindowStateStore,
)


@pytest.fixture(scope="module")
def app():
    instance = QApplication.instance() or QApplication([])
    yield instance


def test_window_spec_validates_identity_factory_and_geometry():
    with pytest.raises(ValueError):
        WindowSpec("", "Title", lambda: QWidget())
    with pytest.raises(TypeError):
        WindowSpec("settings", "Settings", None)
    with pytest.raises(ValueError):
        WindowSpec("settings", "Settings", lambda: QWidget(), minimum_size=(500, 400), maximum_size=(300, 200))


def test_state_store_returns_isolated_snapshots():
    store = WindowStateStore()
    store.save("settings", {"x": 10, "y": 20, "width": 500, "height": 300})
    state = store.load("settings")
    state["x"] = 999
    assert store.load("settings")["x"] == 10
    assert store.remove("settings") is True
    assert store.remove("settings") is False


def test_window_manager_registers_and_opens_singleton_windows(app):
    manager = WindowManager()
    manager.register(WindowSpec("settings", "Settings", lambda: QWidget()))
    opened = []
    manager.window_opened.connect(lambda *args: opened.append(args))
    first = manager.open("settings")
    second = manager.open("settings")
    assert first is second
    assert len(manager.instances("settings")) == 1
    assert opened == [("settings", "settings")]
    manager.close_all()


def test_window_manager_toggle_hides_and_reopens_existing_window(app):
    manager = WindowManager()
    manager.register(WindowSpec("control", "Control", lambda: QWidget(), close_to_hide=True))
    window = manager.toggle("control")
    assert window.isVisible()
    manager.toggle("control")
    assert window.isHidden()
    manager.toggle("control")
    assert window.isVisible()
    manager.close_all()


def test_close_to_hide_keeps_window_registered_until_forced_close(app):
    manager = WindowManager()
    manager.register(WindowSpec("avatar", "Avatar", lambda: QWidget(), close_to_hide=True))
    window = manager.open("avatar")
    window.close()
    assert manager.get("avatar") is window
    assert window.isHidden()
    assert manager.close("avatar") is True
    assert manager.get("avatar") is None


def test_window_manager_supports_factory_signatures(app):
    manager = WindowManager()
    parent = QWidget()
    manager = WindowManager(parent)
    manager.register(WindowSpec("one", "One", lambda: QWidget()))
    manager.register(WindowSpec("two", "Two", lambda parent: QWidget(parent)))
    manager.register(WindowSpec("three", "Three", lambda parent, params: QWidget(parent)))
    assert manager.open("one") is not None
    assert manager.open("two") is not None
    assert manager.open("three", params={"source": "test"}) is not None
    manager.close_all()


def test_window_manager_enforces_permission_and_instance_limits(app):
    manager = WindowManager(permission_check=lambda spec: spec.window_id != "private")
    manager.register(WindowSpec("private", "Private", lambda: QWidget()))
    manager.register(WindowSpec("multi", "Multi", lambda: QWidget(), singleton=False, max_instances=2))
    with pytest.raises(WindowPermissionError):
        manager.open("private")
    manager.open("multi")
    manager.open("multi")
    with pytest.raises(WindowLimitError):
        manager.open("multi")
    assert len(manager.instances("multi")) == 2
    manager.close_all()


def test_window_manager_persists_and_restores_geometry(app):
    store = WindowStateStore()
    store.save("settings", {"x": 30, "y": 40, "width": 640, "height": 480})
    manager = WindowManager(state_store=store)
    manager.register(WindowSpec("settings", "Settings", lambda: QWidget()))
    window = manager.open("settings")
    assert window.width() >= 320
    assert window.height() >= 220
    assert window.geometry().width() > 0
    manager.close("settings")
    assert store.load("settings") is not None


def test_window_manager_reports_failures_and_removes_bad_factories(app):
    manager = WindowManager()
    manager.register(WindowSpec("broken", "Broken", lambda: 42))
    errors = []
    manager.window_failed.connect(lambda *args: errors.append(args))
    with pytest.raises(TypeError):
        manager.open("broken")
    assert errors and errors[0][0] == "broken"
    assert manager.instances("broken") == ()


def test_window_manager_unregister_requires_explicit_close(app):
    manager = WindowManager()
    manager.register(WindowSpec("settings", "Settings", lambda: QWidget()))
    manager.open("settings")
    with pytest.raises(Exception):
        manager.unregister("settings")
    assert manager.unregister("settings", close=True) is True
    assert manager.get("settings") is None


def test_window_manager_snapshot_omits_widget_objects_and_parameters(app):
    manager = WindowManager()
    manager.register(WindowSpec("settings", "Settings", lambda: QWidget()))
    manager.open("settings", params={"private": "secret"})
    snapshot = manager.snapshot()
    assert snapshot["open_windows"][0]["window_id"] == "settings"
    assert "widget" not in snapshot["open_windows"][0]
    assert "secret" not in repr(snapshot)
    manager.close_all()


def test_modal_window_factory_returns_dialog_and_sets_modal_flag(app):
    manager = WindowManager()
    manager.register(WindowSpec("confirm", "Confirm", lambda: QDialog(), modal=True))
    dialog = manager.open("confirm")
    assert isinstance(dialog, QDialog)
    assert dialog.isModal()
    manager.close_all()
