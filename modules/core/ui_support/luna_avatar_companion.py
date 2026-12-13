"""Persistent Windows desktop companion for the shared LUNA avatar widget.

Closing VEIO's main window hides the workspace but keeps the process, voice,
behavior controller and the *same* avatar widget alive in a transparent,
frameless, always-on-top desktop window. The system tray owns restore/exit.
"""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QEvent, QObject, QPoint, QRect, QSettings, QTimer, Qt, Signal
from PySide6.QtGui import QCursor, QGuiApplication, QIcon
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QSystemTrayIcon,
    QStyle,
    QVBoxLayout,
    QWidget,
)


class _DragHandle(QFrame):
    """Small title strip used to move the companion without stealing avatar input."""

    def __init__(self, owner: "LunaFloatingAvatarWindow"):
        super().__init__(owner)
        self._owner = owner
        self._drag_offset: QPoint | None = None
        self.setObjectName("lunaFloatingDragHandle")
        self.setCursor(Qt.CursorShape.SizeAllCursor)

    def mousePressEvent(self, event):  # noqa: N802 - Qt override
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_offset = event.globalPosition().toPoint() - self._owner.frameGeometry().topLeft()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):  # noqa: N802 - Qt override
        if self._drag_offset is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self._owner.move(event.globalPosition().toPoint() - self._drag_offset)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):  # noqa: N802 - Qt override
        was_dragging = self._drag_offset is not None
        self._drag_offset = None
        if was_dragging:
            self._owner.finish_drag()
        super().mouseReleaseEvent(event)


class LunaFloatingAvatarWindow(QWidget):
    """Transparent desktop surface that hosts the application's existing avatar."""

    contextMenuRequested = Signal()
    closeRequested = Signal()
    filesDropped = Signal(list)

    MAX_DROP_FILES = 10
    _DEFAULT_DROP_HINT = "اسحب الملفات إلى LUNA لإرفاقها — الإرسال بعد ضغطك على إرسال"

    def __init__(self, always_on_top: bool = True, settings: QSettings | None = None):
        super().__init__(None)
        self._settings = settings or QSettings("VEIO", "VEIO")
        self._snap_to_edge = bool(self._settings.value("avatar/floating_snap_to_edge", True, type=bool))
        self._geometry_save_timer = QTimer(self)
        self._geometry_save_timer.setSingleShot(True)
        self._geometry_save_timer.setInterval(260)
        self._geometry_save_timer.timeout.connect(self._save_geometry)
        self.setObjectName("lunaFloatingAvatarWindow")
        self.setWindowTitle("LUNA — VEIO Desktop Companion")
        self.setAccessibleName("LUNA floating desktop companion")
        self.setAccessibleDescription("Moveable, always-on-top LUNA avatar")
        self._always_on_top = bool(always_on_top)
        self._avatar: QWidget | None = None
        self._avatar_accepts_drops_before = False
        self._drop_targets: list[QWidget] = []
        self._drop_hint_text = self._DEFAULT_DROP_HINT
        self._position_initialized = False
        self.setAcceptDrops(True)

        flags = Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint
        if self._always_on_top:
            flags |= Qt.WindowType.WindowStaysOnTopHint
        self.setWindowFlags(flags)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        # Let the app behind LUNA keep keyboard focus when the companion first appears.
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(lambda _point: self.contextMenuRequested.emit())

        self._surface = QFrame(self)
        self._surface.setObjectName("lunaFloatingSurface")
        self._register_drop_target(self._surface)
        self._surface.setStyleSheet(
            """
            QFrame#lunaFloatingSurface {
                background: rgba(8, 18, 31, 226);
                border: 1px solid rgba(112, 218, 244, 150);
                border-radius: 18px;
            }
            QLabel#lunaFloatingTitle {
                color: #DDF8FF;
                font: 600 10pt "Segoe UI";
                background: transparent;
                border: 0;
            }
            QPushButton#lunaFloatingControl {
                color: #DDF8FF;
                background: rgba(95, 174, 202, 42);
                border: 1px solid rgba(126, 214, 238, 72);
                border-radius: 8px;
                min-width: 28px;
                max-width: 28px;
                min-height: 25px;
                max-height: 25px;
                font: 10pt "Segoe UI";
            }
            QPushButton#lunaFloatingControl:hover {
                background: rgba(95, 174, 202, 100);
            }
            """
        )

        outer = QVBoxLayout(self)
        outer.setContentsMargins(2, 2, 2, 2)
        outer.addWidget(self._surface)

        self._layout = QVBoxLayout(self._surface)
        self._layout.setContentsMargins(9, 7, 9, 9)
        self._layout.setSpacing(5)

        header = QHBoxLayout()
        header.setContentsMargins(1, 0, 1, 0)
        header.setSpacing(5)
        self._drag_handle = _DragHandle(self)
        drag_layout = QHBoxLayout(self._drag_handle)
        drag_layout.setContentsMargins(3, 0, 0, 0)
        self._title = QLabel("LUNA  ·  عايمة على سطح المكتب")
        self._title.setObjectName("lunaFloatingTitle")
        drag_layout.addWidget(self._title)
        header.addWidget(self._drag_handle, 1)
        self._register_drop_target(self._drag_handle)
        self._register_drop_target(self._title)

        self._open_button = QPushButton("↗")
        self._open_button.setObjectName("lunaFloatingControl")
        self._open_button.setToolTip("فتح نافذة VEIO")
        self._open_button.setAccessibleName("فتح VEIO")
        header.addWidget(self._open_button)

        self._hide_button = QPushButton("—")
        self._hide_button.setObjectName("lunaFloatingControl")
        self._hide_button.setToolTip("إخفاء LUNA إلى شريط النظام")
        self._hide_button.setAccessibleName("إخفاء LUNA")
        header.addWidget(self._hide_button)

        self._exit_button = QPushButton("×")
        self._exit_button.setObjectName("lunaFloatingControl")
        self._exit_button.setToolTip("إنهاء VEIO بالكامل")
        self._exit_button.setAccessibleName("إنهاء VEIO بالكامل")
        self._exit_button.setStyleSheet(
            "QPushButton#lunaFloatingControl { color: #FFB9C1; }"
            "QPushButton#lunaFloatingControl:hover { background: rgba(224, 80, 100, 130); }"
        )
        header.addWidget(self._exit_button)
        self._layout.addLayout(header)

        self._avatar_layout = QVBoxLayout()
        self._avatar_layout.setContentsMargins(0, 0, 0, 0)
        self._avatar_layout.setSpacing(0)
        self._layout.addLayout(self._avatar_layout)

        self._drop_hint = QLabel(self._DEFAULT_DROP_HINT)
        self._drop_hint.setObjectName("lunaFloatingDropHint")
        self._drop_hint.setWordWrap(True)
        self._drop_hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._drop_hint.setStyleSheet(
            "QLabel#lunaFloatingDropHint {"
            " color: rgba(175, 224, 238, 190);"
            " font: 8pt \"Segoe UI\";"
            " background: transparent; border: 0; padding: 2px 4px;"
            "}"
        )
        self._layout.addWidget(self._drop_hint)
        self._register_drop_target(self._drop_hint)

        self.setMinimumSize(150, 190)
        self.adjustSize()

    @staticmethod
    def local_file_paths(mime_data, *, limit: int = MAX_DROP_FILES) -> list[str]:
        """Extract existing local files only; never read content or accept remote URLs."""
        try:
            if mime_data is None or not mime_data.hasUrls():
                return []
            cap = max(1, min(LunaFloatingAvatarWindow.MAX_DROP_FILES, int(limit)))
            urls = list(mime_data.urls())[: cap * 4]
        except (AttributeError, TypeError, ValueError, RuntimeError):
            return []

        paths: list[str] = []
        seen: set[str] = set()
        for url in urls:
            if len(paths) >= cap:
                break
            try:
                if not url.isLocalFile():
                    continue
                raw_path = str(url.toLocalFile() or "").strip()
                if not raw_path:
                    continue
                path = Path(raw_path).expanduser().resolve(strict=True)
                if not path.is_file():
                    continue
                normalized = str(path)
            except (AttributeError, OSError, RuntimeError, TypeError, ValueError):
                continue
            key = normalized.casefold()
            if key in seen:
                continue
            seen.add(key)
            paths.append(normalized)
        return paths

    def _register_drop_target(self, widget: QWidget) -> None:
        widget.setAcceptDrops(True)
        widget.installEventFilter(self)
        self._drop_targets.append(widget)

    def _set_drop_hint(self, text: str, *, active: bool = False) -> None:
        self._drop_hint_text = str(text)
        self._drop_hint.setText(self._drop_hint_text)
        if active:
            self._drop_hint.setStyleSheet(
                "QLabel#lunaFloatingDropHint {"
                " color: #E7FCFF; font: 600 8pt \"Segoe UI\";"
                " background: rgba(57, 166, 194, 70);"
                " border: 1px dashed rgba(129, 229, 248, 180);"
                " border-radius: 7px; padding: 4px;"
                "}"
            )
        else:
            self._drop_hint.setStyleSheet(
                "QLabel#lunaFloatingDropHint {"
                " color: rgba(175, 224, 238, 190);"
                " font: 8pt \"Segoe UI\";"
                " background: transparent; border: 0; padding: 2px 4px;"
                "}"
            )

    def _restore_drop_hint(self) -> None:
        self._set_drop_hint(self._DEFAULT_DROP_HINT)

    def _handle_drop_event(self, event) -> bool:
        event_type = event.type()
        if event_type in (QEvent.Type.DragEnter, QEvent.Type.DragMove):
            paths = self.local_file_paths(event.mimeData())
            if paths:
                self._set_drop_hint("أفلت الملفات هنا لإضافتها إلى مرفقات المحادثة", active=True)
                event.acceptProposedAction()
            else:
                event.ignore()
            return True
        if event_type == QEvent.Type.DragLeave:
            event.accept()
            self._restore_drop_hint()
            return True
        if event_type == QEvent.Type.Drop:
            paths = self.local_file_paths(event.mimeData())
            if not paths:
                event.ignore()
                self._restore_drop_hint()
                return True
            event.acceptProposedAction()
            self._set_drop_hint(
                f"تم تسليم {len(paths)} ملف إلى المرفقات — اضغط إرسال عندما تكون جاهزًا"
            )
            self.filesDropped.emit(paths)
            QTimer.singleShot(2600, self._restore_drop_hint)
            return True
        return False

    def eventFilter(self, watched, event):  # noqa: N802 - Qt override
        if watched in self._drop_targets and self._handle_drop_event(event):
            return True
        return super().eventFilter(watched, event)

    def dragEnterEvent(self, event):  # noqa: N802 - Qt override
        if not self._handle_drop_event(event):
            event.ignore()

    def dragMoveEvent(self, event):  # noqa: N802 - Qt override
        if not self._handle_drop_event(event):
            event.ignore()

    def dragLeaveEvent(self, event):  # noqa: N802 - Qt override
        if not self._handle_drop_event(event):
            event.ignore()

    def dropEvent(self, event):  # noqa: N802 - Qt override
        if not self._handle_drop_event(event):
            event.ignore()

    @property
    def avatar(self) -> QWidget | None:
        return self._avatar

    @property
    def always_on_top(self) -> bool:
        return self._always_on_top

    @property
    def snap_to_edge(self) -> bool:
        return self._snap_to_edge

    def set_snap_to_edge(self, enabled: bool) -> None:
        self._snap_to_edge = bool(enabled)
        self._settings.setValue("avatar/floating_snap_to_edge", self._snap_to_edge)
        if self._snap_to_edge and self.isVisible():
            self.finish_drag()

    def _screen_for_rect(self, rect: QRect | None = None):
        screens = QGuiApplication.screens()
        if not screens:
            return QGuiApplication.primaryScreen()
        rect = rect or self.frameGeometry()
        ranked = []
        for screen in screens:
            intersection = rect.intersected(screen.availableGeometry())
            area = max(0, intersection.width()) * max(0, intersection.height())
            ranked.append((area, screen))
        best_area, best_screen = max(ranked, key=lambda item: item[0])
        if best_area > 0:
            return best_screen
        return (
            QGuiApplication.screenAt(rect.center())
            or QGuiApplication.screenAt(QCursor.pos())
            or QGuiApplication.primaryScreen()
        )

    def _clamped_position(self, point: QPoint) -> QPoint:
        rect = QRect(point, self.size())
        screen = self._screen_for_rect(rect)
        if screen is None:
            return point
        area = screen.availableGeometry()
        max_x = max(area.left(), area.right() - self.width() + 1)
        max_y = max(area.top(), area.bottom() - self.height() + 1)
        return QPoint(
            min(max(point.x(), area.left()), max_x),
            min(max(point.y(), area.top()), max_y),
        )

    def finish_drag(self) -> None:
        """Keep LUNA recoverable and optionally snap it to the nearest screen edge."""
        point = self.pos()
        rect = QRect(point, self.size())
        screen = self._screen_for_rect(rect)
        if screen is not None and self._snap_to_edge:
            area = screen.availableGeometry()
            candidates = [
                (abs(rect.left() - area.left()), QPoint(area.left(), point.y())),
                (abs(rect.right() - area.right()), QPoint(area.right() - self.width() + 1, point.y())),
                (abs(rect.top() - area.top()), QPoint(point.x(), area.top())),
                (abs(rect.bottom() - area.bottom()), QPoint(point.x(), area.bottom() - self.height() + 1)),
            ]
            distance, snapped = min(candidates, key=lambda item: item[0])
            if distance <= 38:
                point = snapped
        self.move(self._clamped_position(point))
        self._schedule_geometry_save()

    def _schedule_geometry_save(self) -> None:
        if getattr(self, "_position_initialized", False):
            self._geometry_save_timer.start()

    def _save_geometry(self) -> None:
        self._settings.setValue("avatar/floating/x", self.x())
        self._settings.setValue("avatar/floating/y", self.y())
        self._settings.sync()

    def _restore_position(self) -> None:
        saved_x = self._settings.value("avatar/floating/x", None)
        saved_y = self._settings.value("avatar/floating/y", None)
        point = None
        if saved_x is not None and saved_y is not None:
            try:
                point = QPoint(int(saved_x), int(saved_y))
            except (TypeError, ValueError):
                point = None
        if point is None:
            screen = QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()
            if screen is not None:
                area = screen.availableGeometry()
                point = QPoint(area.right() - self.width() - 24, area.bottom() - self.height() - 36)
            else:
                point = self.pos()
        self.move(self._clamped_position(point))

    def _on_screen_removed(self, _screen) -> None:
        QTimer.singleShot(0, self._restore_position)

    def moveEvent(self, event):  # noqa: N802 - Qt override
        super().moveEvent(event)
        self._schedule_geometry_save()

    def set_hide_allowed(self, allowed: bool) -> None:
        self._hide_button.setEnabled(bool(allowed))
        self._hide_button.setToolTip(
            "إخفاء LUNA إلى شريط النظام" if allowed else "شريط النظام غير متاح؛ استخدم قائمة الشخصية لفتح VEIO أو إنهائه"
        )

    def set_actions(self, show_main, hide_companion, request_exit) -> None:
        self._open_button.clicked.connect(show_main)
        self._hide_button.clicked.connect(hide_companion)
        self._exit_button.clicked.connect(request_exit)
        self._show_main = show_main
        self._hide_companion = hide_companion
        self._request_exit = request_exit

    def attach_avatar(self, avatar: QWidget) -> None:
        if self._avatar is avatar and self._avatar.parentWidget() is self._surface:
            avatar.show()
            return
        if self._avatar is not None:
            self._avatar_layout.removeWidget(self._avatar)
            self._avatar.removeEventFilter(self)
            self._avatar.setAcceptDrops(self._avatar_accepts_drops_before)
            if self._avatar in self._drop_targets:
                self._drop_targets.remove(self._avatar)
            self._avatar.setParent(None)
        self._avatar = avatar
        self._avatar_accepts_drops_before = avatar.acceptDrops()
        avatar.setAcceptDrops(True)
        avatar.installEventFilter(self)
        if avatar not in self._drop_targets:
            self._drop_targets.append(avatar)
        self._avatar_layout.addWidget(avatar, 0, Qt.AlignmentFlag.AlignHCenter)
        avatar.show()
        self.adjustSize()

    def detach_avatar(self) -> QWidget | None:
        avatar = self._avatar
        if avatar is not None:
            self._avatar_layout.removeWidget(avatar)
            avatar.removeEventFilter(self)
            avatar.setAcceptDrops(self._avatar_accepts_drops_before)
            if avatar in self._drop_targets:
                self._drop_targets.remove(avatar)
            avatar.setParent(None)
            self._avatar = None
        self.adjustSize()
        return avatar

    def set_always_on_top(self, enabled: bool) -> None:
        enabled = bool(enabled)
        if enabled == self._always_on_top:
            return
        self._always_on_top = enabled
        flags = self.windowFlags()
        if enabled:
            flags |= Qt.WindowType.WindowStaysOnTopHint
        else:
            flags &= ~Qt.WindowType.WindowStaysOnTopHint
        was_visible = self.isVisible()
        position = self.pos()
        self.setWindowFlags(flags)
        self.move(position)
        if was_visible:
            self.show()
            self.raise_()

    def showEvent(self, event):  # noqa: N802 - Qt override
        super().showEvent(event)
        if not self._position_initialized:
            self._position_initialized = True
            app = QGuiApplication.instance()
            if app is not None:
                try:
                    app.screenRemoved.connect(self._on_screen_removed)
                except (AttributeError, RuntimeError):
                    pass
            self._restore_position()

    def contextMenuEvent(self, event):  # noqa: N802 - Qt override
        event.accept()
        self.contextMenuRequested.emit()

    def closeEvent(self, event):  # noqa: N802 - Qt override
        # Closing the floating surface must never kill the companion process.
        event.ignore()
        self.closeRequested.emit()


class LunaAvatarCompanionController(QObject):
    """Moves one avatar widget between VEIO's welcome page and a desktop overlay."""

    alwaysOnTopChanged = Signal(bool)
    companionVisibilityChanged = Signal(bool)
    trayAvailabilityChanged = Signal(bool)
    filesDropped = Signal(list)

    def __init__(
        self,
        app: QApplication,
        main_window: QWidget,
        avatar: QWidget,
        home_layout,
        icon: QIcon | None = None,
        home_layout_index: int = 1,
        always_on_top: bool = True,
    ):
        super().__init__(main_window)
        self._app = app
        self._main_window = main_window
        self._avatar = avatar
        self._home_layout = home_layout
        self._home_layout_index = max(0, int(home_layout_index))
        self._exit_requested = False
        self._tray: QSystemTrayIcon | None = None
        self._tray_menu: QMenu | None = None
        self._tray_available = bool(QSystemTrayIcon.isSystemTrayAvailable())

        # Hidden windows must not terminate the Qt event loop; the tray/overlay
        # remain the user's visible controls while the main workspace is closed.
        self._app.setQuitOnLastWindowClosed(False)

        self._floating = LunaFloatingAvatarWindow(always_on_top=always_on_top)
        self._floating.set_actions(self.show_main_window, self.hide_companion, self.exit_application)
        self._floating.filesDropped.connect(self.filesDropped.emit)
        self._floating.contextMenuRequested.connect(self._show_companion_menu)
        self._floating.closeRequested.connect(self._on_floating_close)

        self._main_window.installEventFilter(self)
        self._create_tray_icon(icon or self._app.windowIcon())
        self._floating.set_hide_allowed(self._tray_available)

    @property
    def tray_available(self) -> bool:
        return self._tray_available

    @property
    def floating_window(self) -> LunaFloatingAvatarWindow:
        return self._floating

    @property
    def is_floating(self) -> bool:
        return self._floating.isVisible() and self._floating.avatar is self._avatar

    def _create_tray_icon(self, icon: QIcon | None) -> None:
        if not self._tray_available:
            self.trayAvailabilityChanged.emit(False)
            return
        tray_icon = icon if icon is not None and not icon.isNull() else self._app.style().standardIcon(
            QStyle.StandardPixmap.SP_ComputerIcon
        )
        self._tray = QSystemTrayIcon(tray_icon, self)
        self._tray.setToolTip("LUNA — VEIO desktop companion")
        self._tray_menu = QMenu()
        open_action = self._tray_menu.addAction("فتح VEIO")
        open_action.triggered.connect(self.show_main_window)
        show_action = self._tray_menu.addAction("إظهار LUNA العائمة")
        show_action.triggered.connect(lambda: self.show_floating(hide_main=False))
        hide_action = self._tray_menu.addAction("إخفاء LUNA")
        hide_action.triggered.connect(self.hide_companion)
        self._tray_menu.addSeparator()
        self._top_action = self._tray_menu.addAction("LUNA دائمًا فوق النوافذ")
        self._top_action.setCheckable(True)
        self._top_action.setChecked(self._floating.always_on_top)
        self._top_action.toggled.connect(self.set_always_on_top)
        self._snap_action = self._tray_menu.addAction("التقاط LUNA عند حافة الشاشة")
        self._snap_action.setCheckable(True)
        self._snap_action.setChecked(self._floating.snap_to_edge)
        self._snap_action.toggled.connect(self.set_snap_to_edge)
        self._tray_menu.addSeparator()
        exit_action = self._tray_menu.addAction("إنهاء VEIO بالكامل")
        exit_action.triggered.connect(self.exit_application)
        self._tray.setContextMenu(self._tray_menu)
        self._tray.activated.connect(self._on_tray_activated)
        self._tray.show()
        self.trayAvailabilityChanged.emit(True)

    def _move_avatar_to_floating(self) -> None:
        if self._floating.avatar is self._avatar:
            return
        self._home_layout.removeWidget(self._avatar)
        self._avatar.setParent(None)
        self._floating.attach_avatar(self._avatar)

    def _move_avatar_to_main(self) -> None:
        if self._floating.avatar is not self._avatar:
            return
        avatar = self._floating.detach_avatar()
        if avatar is None:
            return
        self._home_layout.insertWidget(
            self._home_layout_index,
            avatar,
            0,
            Qt.AlignmentFlag.AlignHCenter,
        )
        avatar.show()

    def show_floating(self, hide_main: bool = True) -> None:
        if self._exit_requested:
            return
        self._move_avatar_to_floating()
        self._floating.show()
        self._floating.raise_()
        if hide_main:
            self._main_window.hide()
        self.companionVisibilityChanged.emit(True)

    def show_main_window(self) -> None:
        if self._exit_requested:
            return
        self._move_avatar_to_main()
        self._floating.hide()
        self._main_window.show()
        if self._main_window.isMaximized():
            self._main_window.showMaximized()
        self._main_window.raise_()
        self._main_window.activateWindow()
        self.companionVisibilityChanged.emit(False)

    def hide_companion(self) -> None:
        self._floating.hide()
        if not self._tray_available:
            self.show_main_window()
        else:
            self.companionVisibilityChanged.emit(False)

    def set_always_on_top(self, enabled: bool) -> None:
        self._floating.set_always_on_top(enabled)
        if self._tray_menu is not None:
            self._top_action.blockSignals(True)
            self._top_action.setChecked(bool(enabled))
            self._top_action.blockSignals(False)
        self.alwaysOnTopChanged.emit(bool(enabled))

    def set_snap_to_edge(self, enabled: bool) -> None:
        self._floating.set_snap_to_edge(enabled)
        if self._tray_menu is not None:
            self._snap_action.blockSignals(True)
            self._snap_action.setChecked(bool(enabled))
            self._snap_action.blockSignals(False)

    def eventFilter(self, watched, event):  # noqa: N802 - Qt override
        if (
            watched is self._main_window
            and event.type() == QEvent.Type.Close
            and not self._exit_requested
            and not self._app.closingDown()
        ):
            # The close button and Alt+F4 both become "minimize to companion".
            event.ignore()
            self.show_floating(hide_main=True)
            return True
        return super().eventFilter(watched, event)

    def _on_tray_activated(self, reason) -> None:
        if reason in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        ):
            self.show_main_window()

    def _show_companion_menu(self) -> None:
        menu = QMenu(self._floating)
        open_action = menu.addAction("فتح نافذة VEIO")
        open_action.triggered.connect(self.show_main_window)
        hide_action = menu.addAction("إخفاء LUNA")
        hide_action.triggered.connect(self.hide_companion)
        menu.addSeparator()
        top_action = menu.addAction("LUNA دائمًا فوق النوافذ")
        top_action.setCheckable(True)
        top_action.setChecked(self._floating.always_on_top)
        top_action.toggled.connect(self.set_always_on_top)
        snap_action = menu.addAction("التقاط LUNA عند حافة الشاشة")
        snap_action.setCheckable(True)
        snap_action.setChecked(self._floating.snap_to_edge)
        snap_action.toggled.connect(self.set_snap_to_edge)
        menu.addSeparator()
        exit_action = menu.addAction("إنهاء VEIO بالكامل")
        exit_action.triggered.connect(self.exit_application)
        menu.exec(QCursor.pos())

    def _on_floating_close(self) -> None:
        if self._tray_available:
            self.hide_companion()
        else:
            self.show_main_window()

    def exit_application(self) -> None:
        if self._exit_requested:
            return
        self._exit_requested = True
        self._main_window.removeEventFilter(self)
        if self._tray is not None:
            self._tray.hide()
        self._floating.hide()
        self._app.quit()

    def shutdown(self) -> None:
        """Release the tray/window hooks when VEIO really exits."""
        self._exit_requested = True
        self._main_window.removeEventFilter(self)
        if self._tray is not None:
            self._tray.hide()
        self._floating.hide()
