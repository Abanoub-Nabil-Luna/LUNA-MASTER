"""Desktop companion contracts: close-to-float, tray restore, one shared avatar."""
import os
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "modules" / "core"


def test_main_window_close_is_a_hide_to_companion_not_process_exit():
    source = (CORE / "ui_support" / "luna_avatar_companion.py").read_text(encoding="utf-8")
    assert "watched is self._main_window" in source
    assert "event.type() == QEvent.Type.Close" in source
    assert "event.ignore()" in source
    assert "self.show_floating(hide_main=True)" in source
    assert "self._app.setQuitOnLastWindowClosed(False)" in source


def test_the_same_avatar_widget_moves_between_workspace_and_desktop_window():
    source = (CORE / "ui_support" / "luna_avatar_companion.py").read_text(encoding="utf-8")
    display = (CORE / "core_vision" / "luna_avatar_display.py").read_text(encoding="utf-8")
    assert "self._avatar = avatar" in source
    assert "self._home_layout.removeWidget(self._avatar)" in source
    assert "self._floating.attach_avatar(self._avatar)" in source
    assert "self._floating.detach_avatar()" in source
    assert "self._home_layout.insertWidget(" in source
    assert "LunaAvatarHost(self, controller=self._fallback)" in display


def test_floating_window_is_transparent_frameless_draggable_and_always_on_top():
    source = (CORE / "ui_support" / "luna_avatar_companion.py").read_text(encoding="utf-8")
    assert "Qt.WindowType.FramelessWindowHint" in source
    assert "Qt.WindowType.WindowStaysOnTopHint" in source
    assert "Qt.WidgetAttribute.WA_TranslucentBackground" in source
    assert "Qt.WidgetAttribute.WA_ShowWithoutActivating, True" in source
    assert "event.globalPosition().toPoint()" in source
    assert "def set_always_on_top(self, enabled: bool)" in source
    assert "QGuiApplication.primaryScreen()" in source


def test_system_tray_can_restore_float_hide_and_exit_the_application():
    source = (CORE / "ui_support" / "luna_avatar_companion.py").read_text(encoding="utf-8")
    assert "QSystemTrayIcon.isSystemTrayAvailable()" in source
    assert "self._tray.setContextMenu(self._tray_menu)" in source
    assert "open_action.triggered.connect(self.show_main_window)" in source
    assert "show_action.triggered.connect(lambda: self.show_floating(hide_main=False))" in source
    assert "hide_action.triggered.connect(self.hide_companion)" in source
    assert "exit_action.triggered.connect(self.exit_application)" in source
    assert "self._app.quit()" in source
    assert "self._tray.hide()" in source


def test_float_remains_recoverable_without_a_system_tray():
    source = (CORE / "ui_support" / "luna_avatar_companion.py").read_text(encoding="utf-8")
    assert "if not self._tray_available:" in source
    assert "self._floating.set_hide_allowed(self._tray_available)" in source
    assert "if not self._tray_available:\n            self.show_main_window()" in source
    assert "self._on_floating_close" in source


def test_main_integrates_close_behavior_tray_menu_and_shortcut():
    from main_source import main_source as _main_source
    main = _main_source()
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
    from main_source import main_source as _main_source
    main = _main_source()
    source = (CORE / "ui_support" / "luna_avatar_companion.py").read_text(encoding="utf-8")
    assert "app.aboutToQuit.connect(VOICE_SERVICES.stop_all)" in main
    assert "app.aboutToQuit.connect(persist_chats)" in main
    assert "def shutdown(self)" in source
    assert "def exit_application(self)" in source


def test_windows_packaging_includes_the_background_companion_controller():
    spec = (ROOT / "VEIO.spec").read_text(encoding="utf-8")
    from main_source import main_source as _main_source
    main = _main_source()
    assert '"luna_avatar_companion"' in spec
    assert "from luna_avatar_companion import LunaAvatarCompanionController" in main


# These runtime tests exercise real Qt window reparenting and close-event flow.
# CI sets QT_QPA_PLATFORM=offscreen so they do not require an interactive desktop.


@pytest.fixture(scope="module")
def qt_application():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    try:
        from PySide6.QtWidgets import QApplication
    except ImportError as error:
        pytest.skip(f"لا يمكن تحميل عناصر Qt في هذه البيئة (مكتبات النظام ناقصة): {error}")

    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    if not isinstance(app, QApplication):
        pytest.skip(
            "QCoreApplication مثبتة من اختبار آخر في نفس العملية — "
            "اختبارات النوافذ تحتاج QApplication حقيقية"
        )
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


def _make_companion(qt_application):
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



def test_floating_companion_persists_position_and_supports_edge_snap_across_displays():
    source = (CORE / "ui_support" / "luna_avatar_companion.py").read_text(encoding="utf-8")
    assert "QSettings" in source
    assert '"avatar/floating/x"' in source
    assert '"avatar/floating/y"' in source
    assert "def _clamped_position(" in source
    assert "QGuiApplication.screens()" in source
    assert "def finish_drag(" in source
    assert "def set_snap_to_edge(" in source
    assert "avatar/floating_snap_to_edge" in source
    assert "app.screenRemoved.connect(self._on_screen_removed)" in source


def test_snap_to_edge_is_available_from_both_tray_and_floating_menus():
    source = (CORE / "ui_support" / "luna_avatar_companion.py").read_text(encoding="utf-8")
    assert 'self._snap_action = self._tray_menu.addAction("التقاط LUNA عند حافة الشاشة")' in source
    assert 'snap_action = menu.addAction("التقاط LUNA عند حافة الشاشة")' in source


def test_floating_window_clamps_off_screen_positions_and_restores_persisted_location(qt_application, tmp_path):
    from PySide6.QtCore import QSettings, QPoint
    from PySide6.QtGui import QGuiApplication
    from luna_avatar_companion import LunaFloatingAvatarWindow

    settings = QSettings(str(tmp_path / "floating.ini"), QSettings.Format.IniFormat)
    settings.setValue("avatar/floating/x", -5000)
    settings.setValue("avatar/floating/y", -5000)
    settings.setValue("avatar/floating_snap_to_edge", False)

    window = LunaFloatingAvatarWindow(settings=settings)
    window._position_initialized = True
    window._restore_position()
    qt_application.processEvents()

    screen = QGuiApplication.primaryScreen()
    assert screen is not None
    area = screen.availableGeometry()
    assert window.pos().x() >= area.left()
    assert window.pos().y() >= area.top()

    window.move(QPoint(area.left() + 30, area.top() + 40))
    window._save_geometry()
    restored = LunaFloatingAvatarWindow(settings=settings)
    restored._position_initialized = True
    restored._restore_position()

    assert restored.pos() == QPoint(area.left() + 30, area.top() + 40)
    window.deleteLater()
    restored.deleteLater()
    qt_application.processEvents()



def test_title_click_does_not_snap_window_unless_a_drag_was_started():
    source = (CORE / "ui_support" / "luna_avatar_companion.py").read_text(encoding="utf-8")
    release = source.split("def mouseReleaseEvent", 1)[1].split("class LunaFloatingAvatarWindow", 1)[0]
    assert "was_dragging = self._drag_offset is not None" in release
    assert "if was_dragging:" in release
    assert "self._owner.finish_drag()" in release


def test_floating_companion_accepts_only_existing_local_files(tmp_path):
    from pathlib import Path
    from modules.core.ui_support.luna_avatar_companion import LunaFloatingAvatarWindow

    first = tmp_path / "first.txt"
    second = tmp_path / "second.txt"
    first.write_text("first", encoding="utf-8")
    second.write_text("second", encoding="utf-8")

    class FakeUrl:
        def __init__(self, path, local=True):
            self.path = str(path)
            self.local = local

        def isLocalFile(self):
            return self.local

        def toLocalFile(self):
            return self.path

    class FakeMimeData:
        def __init__(self, urls):
            self._urls = urls

        def hasUrls(self):
            return True

        def urls(self):
            return self._urls

    paths = LunaFloatingAvatarWindow.local_file_paths(FakeMimeData([
        FakeUrl(first),
        FakeUrl(first),
        FakeUrl(second),
        FakeUrl("https://example.invalid/remote.txt", local=False),
        FakeUrl(tmp_path / "missing.txt"),
        FakeUrl(tmp_path),
    ]))
    assert paths == [str(first.resolve()), str(second.resolve())]
    assert all(Path(path).is_file() for path in paths)


def test_floating_companion_drop_is_capped_at_ten_local_files(tmp_path):
    from modules.core.ui_support.luna_avatar_companion import LunaFloatingAvatarWindow

    files = []
    for index in range(12):
        path = tmp_path / f"file-{index}.txt"
        path.write_text(str(index), encoding="utf-8")
        files.append(path)

    class FakeUrl:
        def __init__(self, path):
            self.path = str(path)

        def isLocalFile(self):
            return True

        def toLocalFile(self):
            return self.path

    class FakeMimeData:
        def hasUrls(self):
            return True

        def urls(self):
            return [FakeUrl(path) for path in files]

    assert len(LunaFloatingAvatarWindow.local_file_paths(FakeMimeData())) == 10


def test_floating_companion_forwards_dropped_files_to_existing_chat_attachments():
    source = (CORE / "ui_support" / "luna_avatar_companion.py").read_text(encoding="utf-8")
    from main_source import main_source as _main_source
    main = _main_source()

    assert "filesDropped = Signal(list)" in source
    assert "self._floating.filesDropped.connect(self.filesDropped.emit)" in source
    assert "companion_controller.filesDropped.connect(attach_paths)" in main
    assert "companion_controller.filesDropped.connect(attach_paths)" in main
    assert "لا يتم الإرسال تلقائيًا" in main
