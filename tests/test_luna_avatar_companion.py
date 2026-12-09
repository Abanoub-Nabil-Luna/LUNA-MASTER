"""Desktop companion contracts: close-to-float, tray restore, one shared avatar."""
import os
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "modules" / "core"


def test_main_window_close_is_a_hide_to_companion_not_process_exit():
    source = (CORE / "luna_avatar_companion.py").read_text(encoding="utf-8")
    assert "watched is self._main_window" in source
    assert "event.type() == QEvent.Type.Close" in source
    assert "event.ignore()" in source
    assert "self.show_floating(hide_main=True)" in source
    assert "self._app.setQuitOnLastWindowClosed(False)" in source


def test_the_same_avatar_widget_moves_between_workspace_and_desktop_window():
    source = (CORE / "luna_avatar_companion.py").read_text(encoding="utf-8")
    display = (CORE / "luna_avatar_display.py").read_text(encoding="utf-8")
    assert "self._avatar = avatar" in source
    assert "self._home_layout.removeWidget(self._avatar)" in source
    assert "self._floating.attach_avatar(self._avatar)" in source
    assert "self._floating.detach_avatar()" in source
    assert "self._home_layout.insertWidget(" in source
    assert "LunaAvatarHost(self, controller=self._fallback)" in display


def test_floating_window_is_transparent_frameless_draggable_and_always_on_top():
    source = (CORE / "luna_avatar_companion.py").read_text(encoding="utf-8")
    assert "Qt.WindowType.FramelessWindowHint" in source
    assert "Qt.WindowType.WindowStaysOnTopHint" in source
    assert "Qt.WidgetAttribute.WA_TranslucentBackground" in source
    assert "Qt.WidgetAttribute.WA_ShowWithoutActivating, True" in source
    assert "event.globalPosition().toPoint()" in source
    assert "def set_always_on_top(self, enabled: bool)" in source
    assert "QGuiApplication.primaryScreen()" in source


def test_system_tray_can_restore_float_hide_and_exit_the_application():
    source = (CORE / "luna_avatar_companion.py").read_text(encoding="utf-8")
    assert "QSystemTrayIcon.isSystemTrayAvailable()" in source
    assert "self._tray.setContextMenu(self._tray_menu)" in source
    assert "open_action.triggered.connect(self.show_main_window)" in source
    assert "show_action.triggered.connect(lambda: self.show_floating(hide_main=False))" in source
    assert "hide_action.triggered.connect(self.hide_companion)" in source
    assert "exit_action.triggered.connect(self.exit_application)" in source
    assert "self._app.quit()" in source
    assert "self._tray.hide()" in source


def test_float_remains_recoverable_without_a_system_tray():
    source = (CORE / "luna_avatar_companion.py").read_text(encoding="utf-8")
    assert "if not self._tray_available:" in source
    assert "self._floating.set_hide_allowed(self._tray_available)" in source
    assert "if not self._tray_available:\n            self.show_main_window()" in source
    assert "self._on_floating_close" in source


def test_main_integrates_close_behavior_tray_menu_and_shortcut():
    main = (ROOT / "main.py").read_text(encoding="utf-8")
    assert "from luna_avatar_companion import LunaAvatarCompanionController" in main
    assert "app.setQuitOnLastWindowClosed(False)" in main
    assert "desktop_companion_action = hamburger_menu.addAction" in main
    assert "companion_controller = LunaAvatarCompanionController(" in main
    assert "avatar=ev_avatar" in main
    assert "home_layout=empty_layout" in main
    assert "app.aboutToQuit.connect(companion_controller.shutdown)" in main
    assert "Ctrl+Shift+L" in main
    assert "PARTIAL_FEATURES.state['avatar_always_on_top']" in main


def test_floating_window_does_not_disable_real_application_shutdown_hooks():
    main = (ROOT / "main.py").read_text(encoding="utf-8")
    source = (CORE / "luna_avatar_companion.py").read_text(encoding="utf-8")
    assert "app.aboutToQuit.connect(VOICE_SERVICES.stop_all)" in main
    assert "app.aboutToQuit.connect(persist_chats)" in main
    assert "def shutdown(self)" in source
    assert "def exit_application(self)" in source


def test_windows_packaging_includes_the_background_companion_controller():
    spec = (ROOT / "VEIO.spec").read_text(encoding="utf-8")
    main = (ROOT / "main.py").read_text(encoding="utf-8")
    assert '"luna_avatar_companion"' in spec
    assert "from luna_avatar_companion import LunaAvatarCompanionController" in main


# These runtime tests exercise real Qt window reparenting and close-event flow.
# CI sets QT_QPA_PLATFORM=offscreen so they do not require an interactive desktop.


@pytest.fixture(scope="module")
def qt_application():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    previous_quit_policy = app.quitOnLastWindowClosed()
    app.setQuitOnLastWindowClosed(False)
    yield app
    app.setQuitOnLastWindowClosed(previous_quit_policy)
    app.processEvents()


def _force_no_system_tray(monkeypatch):
    from PySide6.QtWidgets import QSystemTrayIcon

    monkeypatch.setattr(
        QSystemTrayIcon,
        "isSystemTrayAvailable",
        staticmethod(lambda: False),
    )


def _make_companion(qt_application, settings=None):
    from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

    from luna_avatar_companion import LunaAvatarCompanionController

    main_window = QWidget()
    home_layout = QVBoxLayout(main_window)
    home_layout.addWidget(QLabel("Welcome"))
    avatar = QLabel("LUNA")
    home_layout.addWidget(avatar)
    home_layout.addWidget(QLabel("Footer"))
    controller = LunaAvatarCompanionController(
        app=qt_application,
        main_window=main_window,
        avatar=avatar,
        home_layout=home_layout,
        home_layout_index=1,
        always_on_top=True,
        settings=settings,
    )
    return main_window, home_layout, avatar, controller


def test_qt_close_reparents_the_same_avatar_and_reopens_veio(qt_application, monkeypatch):
    _force_no_system_tray(monkeypatch)
    main_window, home_layout, avatar, controller = _make_companion(qt_application)
    main_window.show()
    qt_application.processEvents()

    main_window.close()
    qt_application.processEvents()

    assert not main_window.isVisible()
    assert controller.floating_window.isVisible()
    assert controller.floating_window.avatar is avatar
    assert avatar.parentWidget() is controller.floating_window._surface

    controller.show_main_window()
    qt_application.processEvents()

    assert main_window.isVisible()
    assert controller.floating_window.isHidden()
    assert home_layout.indexOf(avatar) == 1
    assert avatar.parentWidget() is main_window

    controller.shutdown()
    main_window.hide()
    main_window.deleteLater()
    qt_application.processEvents()


def test_qt_floating_close_without_tray_restores_the_main_window(qt_application, monkeypatch):
    _force_no_system_tray(monkeypatch)
    main_window, _home_layout, avatar, controller = _make_companion(qt_application)
    main_window.show()
    qt_application.processEvents()

    controller.show_floating(hide_main=True)
    qt_application.processEvents()
    assert not main_window.isVisible()
    assert controller.floating_window.avatar is avatar

    controller.floating_window.close()
    qt_application.processEvents()

    assert main_window.isVisible()
    assert controller.floating_window.isHidden()
    assert avatar.parentWidget() is main_window

    controller.shutdown()
    main_window.hide()
    main_window.deleteLater()
    qt_application.processEvents()



def test_companion_exposes_scale_opacity_and_debounced_geometry_settings():
    source = (CORE / "luna_avatar_companion.py").read_text(encoding="utf-8")
    display = (CORE / "luna_avatar_display.py").read_text(encoding="utf-8")
    assert "def set_avatar_scale(self, scale: float)" in source
    assert "def set_opacity_level(self, opacity: float)" in source
    assert "self.setWindowOpacity(self._opacity)" in source
    assert "def moveEvent(self, event)" in source
    assert "self._settings_timer.setInterval(450)" in source
    assert "settingsChanged = Signal(dict)" in source
    assert "def set_companion_scale(self, scale: float)" in display
    assert "setter(1.0)" in source


def test_qt_companion_restores_and_persists_appearance_and_location(qt_application, monkeypatch):
    _force_no_system_tray(monkeypatch)
    main_window, _home_layout, avatar, controller = _make_companion(
        qt_application,
        settings={
            "x": 32,
            "y": 42,
            "scale": 1.20,
            "opacity": 0.72,
            "always_on_top": False,
        },
    )
    saved = []
    controller.settingsChanged.connect(saved.append)

    controller.show_floating(hide_main=True)
    qt_application.processEvents()

    floating = controller.floating_window
    assert floating.avatar is avatar
    assert floating.avatar_scale == 1.20
    assert floating.opacity_level == 0.72
    assert floating.always_on_top is False
    assert floating.pos().x() == 32
    assert floating.pos().y() == 42

    floating.set_avatar_scale(1.30)
    floating.set_opacity_level(0.80)
    floating.move(48, 64)
    qt_application.processEvents()
    controller.shutdown()

    assert saved
    latest = saved[-1]
    assert latest["scale"] == 1.30
    assert latest["opacity"] == 0.80
    assert latest["x"] == 48
    assert latest["y"] == 64

    main_window.hide()
    main_window.deleteLater()
    qt_application.processEvents()



def test_corrupt_saved_companion_appearance_uses_safe_defaults(qt_application, monkeypatch):
    _force_no_system_tray(monkeypatch)
    main_window, _home_layout, _avatar, controller = _make_companion(
        qt_application,
        settings={
            "scale": "not-a-number",
            "opacity": None,
            "always_on_top": True,
            "x": "bad",
            "y": None,
        },
    )
    floating = controller.floating_window
    assert floating.avatar_scale == 1.0
    assert floating.opacity_level == 0.92
    controller.shutdown()
    main_window.deleteLater()
    qt_application.processEvents()



def test_unopened_companion_does_not_claim_the_desktop_origin(qt_application, monkeypatch):
    _force_no_system_tray(monkeypatch)
    main_window, _home_layout, _avatar, controller = _make_companion(qt_application)
    snapshot = controller.floating_window.settings_snapshot()
    assert snapshot["x"] is None
    assert snapshot["y"] is None
    controller.shutdown()
    main_window.deleteLater()
    qt_application.processEvents()



def test_compact_mode_preserves_the_expanded_avatar_scale(qt_application, monkeypatch):
    _force_no_system_tray(monkeypatch)
    main_window, _home_layout, _avatar, controller = _make_companion(qt_application)
    floating = controller.floating_window
    floating.set_avatar_scale(1.25)
    floating.set_compact_mode(True)
    assert floating.compact_mode is True
    assert floating.avatar_scale == 0.45
    assert floating.expanded_avatar_scale == 1.25

    floating.set_compact_mode(False)
    assert floating.compact_mode is False
    assert floating.avatar_scale == 1.25
    controller.shutdown()
    main_window.deleteLater()
    qt_application.processEvents()


def test_drag_snap_keeps_the_companion_inside_the_available_work_area(qt_application, monkeypatch):
    _force_no_system_tray(monkeypatch)
    main_window, _home_layout, _avatar, controller = _make_companion(qt_application)
    from PySide6.QtGui import QGuiApplication

    screen = QGuiApplication.primaryScreen()
    assert screen is not None
    area = screen.availableGeometry()
    floating = controller.floating_window
    floating.move(area.left() + 3, area.top() + 90)
    assert floating.snap_to_nearest_edge(distance=20)
    assert floating.frameGeometry().left() == area.left()
    assert area.contains(floating.frameGeometry().topLeft())
    controller.shutdown()
    main_window.deleteLater()
    qt_application.processEvents()


def test_fullscreen_hide_mode_restores_only_when_fullscreen_ends(qt_application, monkeypatch):
    import luna_avatar_companion as module

    _force_no_system_tray(monkeypatch)
    monkeypatch.setattr(module, "_foreground_is_fullscreen", lambda: True)
    main_window, _home_layout, _avatar, controller = _make_companion(qt_application)
    controller.show_floating(hide_main=True)
    assert controller.floating_window.isVisible()

    controller.set_fullscreen_behavior("hide")
    assert controller.floating_window.isHidden()
    assert controller._fullscreen_auto_hidden is True

    monkeypatch.setattr(module, "_foreground_is_fullscreen", lambda: False)
    controller._sync_fullscreen_behavior()
    assert controller.floating_window.isVisible()
    assert controller._fullscreen_auto_hidden is False

    controller.hide_companion()
    assert controller.floating_window.isHidden()
    controller._sync_fullscreen_behavior()
    assert controller.floating_window.isHidden()  # A manual hide is not auto-undone.
    controller.shutdown()
    main_window.deleteLater()
    qt_application.processEvents()


def test_fullscreen_compact_mode_restores_the_users_manual_choice(qt_application, monkeypatch):
    import luna_avatar_companion as module

    _force_no_system_tray(monkeypatch)
    monkeypatch.setattr(module, "_foreground_is_fullscreen", lambda: True)
    main_window, _home_layout, _avatar, controller = _make_companion(qt_application)
    controller.show_floating(hide_main=True)
    controller.set_fullscreen_behavior("compact")
    assert controller.floating_window.compact_mode is True

    monkeypatch.setattr(module, "_foreground_is_fullscreen", lambda: False)
    controller._sync_fullscreen_behavior()
    assert controller.floating_window.compact_mode is False

    controller.set_manual_compact(True)
    monkeypatch.setattr(module, "_foreground_is_fullscreen", lambda: True)
    controller._sync_fullscreen_behavior()
    monkeypatch.setattr(module, "_foreground_is_fullscreen", lambda: False)
    controller._sync_fullscreen_behavior()
    assert controller.floating_window.compact_mode is True
    controller.shutdown()
    main_window.deleteLater()
    qt_application.processEvents()


def test_wake_word_and_saved_presence_modes_are_connected_to_companion():
    main = (ROOT / "main.py").read_text(encoding="utf-8")
    assert "companion_controller.show_floating(hide_main=False, bypass_fullscreen=True)" in main
    assert "'avatar_companion_compact'" in main
    assert "'avatar_fullscreen_behavior'" in main
    source = (CORE / "luna_avatar_companion.py").read_text(encoding="utf-8")
    assert "def set_fullscreen_behavior(self, mode: str)" in source
    assert "def _foreground_is_fullscreen() -> bool" in source
    assert "self._fullscreen_timer.setInterval(900)" in source
    assert "self._fullscreen_timer.stop()" in source
