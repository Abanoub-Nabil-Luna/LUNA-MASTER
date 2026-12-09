"""Desktop companion contracts: close-to-float, tray restore, one shared avatar."""
from pathlib import Path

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
