"""Persistent Windows desktop companion for the shared LUNA avatar widget.

Closing VEIO's main window hides the workspace but keeps the process, voice,
behavior controller and the *same* avatar widget alive in a transparent,
frameless, always-on-top desktop window. The system tray owns restore/exit.
"""
from __future__ import annotations

import os
import time

from PySide6.QtCore import QEvent, QObject, QPoint, Qt, QTimer, Signal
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


def _foreground_is_fullscreen() -> bool:
    """Read-only Windows query for a foreground window covering its whole monitor."""
    if os.name != "nt":
        return False
    try:
        import ctypes

        class RECT(ctypes.Structure):
            _fields_ = [
                ("left", ctypes.c_long), ("top", ctypes.c_long),
                ("right", ctypes.c_long), ("bottom", ctypes.c_long),
            ]

        class MONITORINFO(ctypes.Structure):
            _fields_ = [
                ("cbSize", ctypes.c_ulong), ("rcMonitor", RECT),
                ("rcWork", RECT), ("dwFlags", ctypes.c_ulong),
            ]

        user32 = ctypes.WinDLL("user32", use_last_error=True)
        user32.GetForegroundWindow.restype = ctypes.c_void_p
        user32.GetWindowThreadProcessId.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulong)]
        user32.GetWindowRect.argtypes = [ctypes.c_void_p, ctypes.POINTER(RECT)]
        user32.GetWindowRect.restype = ctypes.c_int
        user32.MonitorFromWindow.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
        user32.MonitorFromWindow.restype = ctypes.c_void_p
        user32.GetMonitorInfoW.argtypes = [ctypes.c_void_p, ctypes.POINTER(MONITORINFO)]
        user32.GetMonitorInfoW.restype = ctypes.c_int
        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            return False
        process_id = ctypes.c_ulong()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(process_id))
        if int(process_id.value) == os.getpid():
            return False
        rect = RECT()
        if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
            return False
        monitor = user32.MonitorFromWindow(hwnd, 2)
        if not monitor:
            return False
        info = MONITORINFO()
        info.cbSize = ctypes.sizeof(MONITORINFO)
        if not user32.GetMonitorInfoW(monitor, ctypes.byref(info)):
            return False
        bounds = info.rcMonitor
        width = max(1, bounds.right - bounds.left)
        height = max(1, bounds.bottom - bounds.top)
        area = width * height
        coverage = max(0, rect.right - rect.left) * max(0, rect.bottom - rect.top)
        tolerance = 4
        covers_monitor = (
            rect.left <= bounds.left + tolerance
            and rect.top <= bounds.top + tolerance
            and rect.right >= bounds.right - tolerance
            and rect.bottom >= bounds.bottom - tolerance
        )
        return covers_monitor and coverage >= area * 0.985
    except (AttributeError, OSError, TypeError, ValueError):
        return False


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
        super().mouseReleaseEvent(event)
        if was_dragging:
            self._owner.snap_to_nearest_edge()


class LunaFloatingAvatarWindow(QWidget):
    """Transparent desktop surface that hosts the application's existing avatar."""

    contextMenuRequested = Signal()
    closeRequested = Signal()
    compactRequested = Signal()
    settingsChanged = Signal(dict)

    def __init__(
        self,
        always_on_top: bool = True,
        avatar_scale: float = 1.0,
        opacity: float = 0.92,
        position: tuple[int, int] | None = None,
        compact: bool = False,
    ):
        super().__init__(None)
        self.setObjectName("lunaFloatingAvatarWindow")
        self.setWindowTitle("LUNA — VEIO Desktop Companion")
        self.setAccessibleName("LUNA floating desktop companion")
        self.setAccessibleDescription("Moveable, always-on-top LUNA avatar")
        self._always_on_top = bool(always_on_top)
        self._avatar: QWidget | None = None
        try:
            parsed_scale = float(avatar_scale)
        except (TypeError, ValueError, OverflowError):
            parsed_scale = 1.0
        try:
            parsed_opacity = float(opacity)
        except (TypeError, ValueError, OverflowError):
            parsed_opacity = 0.92
        self._expanded_scale = max(0.65, min(1.50, parsed_scale))
        self._compact_mode = bool(compact)
        self._avatar_scale = 0.45 if self._compact_mode else self._expanded_scale
        self._opacity = max(0.45, min(1.0, parsed_opacity))
        try:
            self._saved_position = QPoint(int(position[0]), int(position[1])) if position is not None else None
        except (TypeError, ValueError, IndexError):
            self._saved_position = None
        self._position_initialized = False

        flags = Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint
        if self._always_on_top:
            flags |= Qt.WindowType.WindowStaysOnTopHint
        self.setWindowFlags(flags)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        # Let the app behind LUNA keep keyboard focus when the companion first appears.
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setWindowOpacity(self._opacity)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(lambda _point: self.contextMenuRequested.emit())

        self._surface = QFrame(self)
        self._surface.setObjectName("lunaFloatingSurface")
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

        self._compact_button = QPushButton("▣")
        self._compact_button.setObjectName("lunaFloatingControl")
        self._compact_button.setToolTip("التبديل بين الوضع المصغّر والعادي")
        self._compact_button.setAccessibleName("تبديل حجم نافذة LUNA")
        self._compact_button.clicked.connect(self.compactRequested.emit)
        header.addWidget(self._compact_button)

        self._smaller_button = QPushButton("A−")
        self._smaller_button.setObjectName("lunaFloatingControl")
        self._smaller_button.setToolTip("تصغير LUNA")
        self._smaller_button.setAccessibleName("تصغير حجم LUNA")
        self._smaller_button.clicked.connect(lambda: self.set_avatar_scale(self._avatar_scale - 0.10))
        header.addWidget(self._smaller_button)

        self._larger_button = QPushButton("A+")
        self._larger_button.setObjectName("lunaFloatingControl")
        self._larger_button.setToolTip("تكبير LUNA")
        self._larger_button.setAccessibleName("تكبير حجم LUNA")
        self._larger_button.clicked.connect(lambda: self.set_avatar_scale(self._avatar_scale + 0.10))
        header.addWidget(self._larger_button)

        self._opacity_button = QPushButton("◐")
        self._opacity_button.setObjectName("lunaFloatingControl")
        self._opacity_button.setToolTip("تغيير شفافية نافذة LUNA")
        self._opacity_button.setAccessibleName("تغيير شفافية LUNA")
        self._opacity_button.clicked.connect(self._cycle_opacity)
        header.addWidget(self._opacity_button)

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
        self._apply_compact_visibility()

        self._avatar_layout = QVBoxLayout()
        self._avatar_layout.setContentsMargins(0, 0, 0, 0)
        self._avatar_layout.setSpacing(0)
        self._layout.addLayout(self._avatar_layout)

        self.setMinimumSize(150, 190)
        self.adjustSize()

    @property
    def avatar(self) -> QWidget | None:
        return self._avatar

    @property
    def always_on_top(self) -> bool:
        return self._always_on_top

    @property
    def avatar_scale(self) -> float:
        return self._avatar_scale

    @property
    def expanded_avatar_scale(self) -> float:
        return self._expanded_scale

    @property
    def compact_mode(self) -> bool:
        return self._compact_mode

    @property
    def opacity_level(self) -> float:
        return self._opacity

    def settings_snapshot(self) -> dict:
        if self._position_initialized:
            x, y = int(self.x()), int(self.y())
        elif self._saved_position is not None:
            x, y = self._saved_position.x(), self._saved_position.y()
        else:
            x = y = None
        return {
            "x": x,
            "y": y,
            "scale": round(self._expanded_scale, 3),
            "opacity": round(self._opacity, 3),
            "compact": bool(self._compact_mode),
            "always_on_top": bool(self._always_on_top),
        }

    def _emit_settings_changed(self) -> None:
        if self._position_initialized:
            self.settingsChanged.emit(self.settings_snapshot())

    def set_avatar_scale(self, scale: float) -> None:
        try:
            value = float(scale)
        except (TypeError, ValueError, OverflowError):
            return
        self._expanded_scale = max(0.65, min(1.50, value))
        self._avatar_scale = 0.45 if self._compact_mode else self._expanded_scale
        self._apply_avatar_scale()
        self.adjustSize()
        self._emit_settings_changed()

    def _apply_avatar_scale(self) -> None:
        if self._avatar is not None:
            setter = getattr(self._avatar, "set_companion_scale", None)
            if callable(setter):
                setter(self._avatar_scale)

    def _apply_compact_visibility(self) -> None:
        for widget in (self._title, self._smaller_button, self._larger_button, self._opacity_button):
            widget.setVisible(not self._compact_mode)
        self.setMinimumSize(110, 135) if self._compact_mode else self.setMinimumSize(150, 190)
        self._compact_button.setToolTip(
            "العودة للحجم العادي" if self._compact_mode else "تصغير LUNA إلى وضع مصغّر"
        )
        self._compact_button.setAccessibleName(
            "العودة للحجم العادي" if self._compact_mode else "تصغير LUNA"
        )

    def set_compact_mode(self, enabled: bool) -> None:
        enabled = bool(enabled)
        if enabled == self._compact_mode:
            return
        self._compact_mode = enabled
        self._avatar_scale = 0.45 if enabled else self._expanded_scale
        self._apply_avatar_scale()
        self._apply_compact_visibility()
        self.adjustSize()
        self._emit_settings_changed()

    def set_opacity_level(self, opacity: float) -> None:
        try:
            value = float(opacity)
        except (TypeError, ValueError, OverflowError):
            return
        self._opacity = max(0.45, min(1.0, value))
        self.setWindowOpacity(self._opacity)
        self._emit_settings_changed()

    def _cycle_opacity(self) -> None:
        presets = (1.0, 0.88, 0.75, 0.60, 0.45)
        next_value = next(
            (value for value in presets if value < self._opacity - 0.04),
            presets[0],
        )
        self.set_opacity_level(next_value)

    def snap_to_nearest_edge(self, distance: int = 28) -> bool:
        """Snap the companion to its nearest work-area edge after a user drag."""
        screen = QGuiApplication.screenAt(self.frameGeometry().center()) or QGuiApplication.primaryScreen()
        if screen is None:
            return False
        area = screen.availableGeometry()
        frame = self.frameGeometry()
        candidates = (
            ("left", abs(frame.left() - area.left())),
            ("right", abs(area.right() - frame.right())),
            ("top", abs(frame.top() - area.top())),
            ("bottom", abs(area.bottom() - frame.bottom())),
        )
        edge, gap = min(candidates, key=lambda item: item[1])
        if gap > max(0, int(distance)):
            return False
        x, y = self.x(), self.y()
        if edge == "left":
            x = area.left()
        elif edge == "right":
            x = area.right() - self.width() + 1
        elif edge == "top":
            y = area.top()
        else:
            y = area.bottom() - self.height() + 1
        x = min(max(x, area.left()), max(area.left(), area.right() - self.width() + 1))
        y = min(max(y, area.top()), max(area.top(), area.bottom() - self.height() + 1))
        self.move(x, y)
        return True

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
            self._avatar.setParent(None)
        self._avatar = avatar
        setter = getattr(avatar, "set_companion_scale", None)
        if callable(setter):
            setter(self._avatar_scale)
        self._avatar_layout.addWidget(avatar, 0, Qt.AlignmentFlag.AlignHCenter)
        avatar.show()
        self.adjustSize()

    def detach_avatar(self) -> QWidget | None:
        avatar = self._avatar
        if avatar is not None:
            self._avatar_layout.removeWidget(avatar)
            setter = getattr(avatar, "set_companion_scale", None)
            if callable(setter):
                setter(1.0)
            avatar.setParent(None)
            self._avatar = None
        self.adjustSize()
        return avatar

    def toggle_compact_mode(self) -> None:
        self.set_manual_compact(not self._manual_compact)

    def set_manual_compact(self, enabled: bool) -> None:
        self._manual_compact = bool(enabled)
        if not (self._fullscreen_behavior == "compact" and _foreground_is_fullscreen()):
            self._floating.set_compact_mode(self._manual_compact)
        self._queue_settings_save(self._floating.settings_snapshot())

    def set_fullscreen_behavior(self, mode: str) -> None:
        value = str(mode or "off").lower()
        if value not in {"off", "hide", "compact"}:
            value = "off"
        self._fullscreen_behavior = value
        self._sync_fullscreen_behavior()
        self._queue_settings_save(self._floating.settings_snapshot())

    def _sync_fullscreen_behavior(self) -> None:
        if self._exit_requested:
            return
        fullscreen = _foreground_is_fullscreen()
        summoned = time.monotonic() < self._fullscreen_override_until
        mode = self._fullscreen_behavior

        if mode == "hide" and fullscreen and not summoned and self._floating.isVisible():
            self._fullscreen_auto_hidden = True
            self._floating.hide()
            self.companionVisibilityChanged.emit(False)
            return

        if mode == "hide" and not fullscreen and self._fullscreen_auto_hidden:
            self._fullscreen_auto_hidden = False
            self.show_floating(hide_main=False)
            return

        if self._fullscreen_auto_hidden and (summoned or mode != "hide"):
            self._fullscreen_auto_hidden = False
            self.show_floating(hide_main=False)

        self._floating.set_compact_mode(
            True if mode == "compact" and fullscreen and not summoned else self._manual_compact
        )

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
            screen = None
            if self._saved_position is not None:
                screen = next(
                    (
                        candidate
                        for candidate in QGuiApplication.screens()
                        if candidate.availableGeometry().contains(self._saved_position)
                    ),
                    None,
                )
            screen = screen or QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()
            if screen is not None:
                area = screen.availableGeometry()
                if self._saved_position is not None and area.contains(self._saved_position):
                    x = min(max(self._saved_position.x(), area.left()), max(area.left(), area.right() - self.width() + 1))
                    y = min(max(self._saved_position.y(), area.top()), max(area.top(), area.bottom() - self.height() + 1))
                    self.move(x, y)
                else:
                    self.move(area.right() - self.width() - 24, area.bottom() - self.height() - 36)
            self._position_initialized = True
            self._emit_settings_changed()

    def moveEvent(self, event):  # noqa: N802 - Qt override
        super().moveEvent(event)
        self._emit_settings_changed()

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
    settingsChanged = Signal(dict)
    companionVisibilityChanged = Signal(bool)
    trayAvailabilityChanged = Signal(bool)

    def __init__(
        self,
        app: QApplication,
        main_window: QWidget,
        avatar: QWidget,
        home_layout,
        icon: QIcon | None = None,
        home_layout_index: int = 1,
        always_on_top: bool = True,
        settings: dict | None = None,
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
        saved = dict(settings or {})
        saved_position = None
        if saved.get("x") is not None and saved.get("y") is not None:
            saved_position = (saved.get("x"), saved.get("y"))
        self._manual_compact = bool(saved.get("compact", False))
        self._fullscreen_behavior = str(saved.get("fullscreen_behavior", "off")).lower()
        if self._fullscreen_behavior not in {"off", "hide", "compact"}:
            self._fullscreen_behavior = "off"
        self._fullscreen_auto_hidden = False
        self._fullscreen_override_until = 0.0
        self._pending_settings: dict = {}
        self._settings_timer = QTimer(self)
        self._settings_timer.setSingleShot(True)
        self._settings_timer.setInterval(450)
        self._settings_timer.timeout.connect(self._flush_settings_save)
        self._fullscreen_timer = QTimer(self)
        self._fullscreen_timer.setInterval(900)
        self._fullscreen_timer.timeout.connect(self._sync_fullscreen_behavior)

        # Hidden windows must not terminate the Qt event loop; the tray/overlay
        # remain the user's visible controls while the main workspace is closed.
        self._app.setQuitOnLastWindowClosed(False)

        self._floating = LunaFloatingAvatarWindow(
            always_on_top=bool(saved.get("always_on_top", always_on_top)),
            avatar_scale=saved.get("scale", 1.0),
            opacity=saved.get("opacity", 0.92),
            position=saved_position,
            compact=self._manual_compact,
        )
        self._floating.settingsChanged.connect(self._queue_settings_save)
        self._floating.compactRequested.connect(self.toggle_compact_mode)
        self._floating.set_actions(self.show_main_window, self.hide_companion, self.exit_application)
        self._floating.contextMenuRequested.connect(self._show_companion_menu)
        self._floating.closeRequested.connect(self._on_floating_close)

        self._main_window.installEventFilter(self)
        self._create_tray_icon(icon or self._app.windowIcon())
        self._floating.set_hide_allowed(self._tray_available)
        self._fullscreen_timer.start()

    @property
    def tray_available(self) -> bool:
        return self._tray_available

    @property
    def floating_window(self) -> LunaFloatingAvatarWindow:
        return self._floating

    @property
    def is_floating(self) -> bool:
        return self._floating.isVisible() and self._floating.avatar is self._avatar

    def _add_appearance_actions(self, menu: QMenu) -> None:
        size_menu = menu.addMenu("حجم LUNA")
        for label, value in (("صغير — 75%", 0.75), ("عادي — 100%", 1.0), ("كبير — 125%", 1.25), ("أكبر — 150%", 1.50)):
            action = size_menu.addAction(label)
            action.triggered.connect(
                lambda checked=False, scale=value: self._floating.set_avatar_scale(scale)
            )
        opacity_menu = menu.addMenu("شفافية النافذة")
        for label, value in (("شفافية منخفضة — 45%", 0.45), ("شفافة — 60%", 0.60), ("متوازنة — 75%", 0.75), ("واضحة — 88%", 0.88), ("معتمة — 100%", 1.0)):
            action = opacity_menu.addAction(label)
            action.triggered.connect(
                lambda checked=False, opacity=value: self._floating.set_opacity_level(opacity)
            )

    def _queue_settings_save(self, settings: dict) -> None:
        self._pending_settings = dict(settings or {})
        self._pending_settings["compact"] = bool(self._manual_compact)
        self._pending_settings["fullscreen_behavior"] = self._fullscreen_behavior
        if not self._exit_requested:
            self._settings_timer.start()

    def _flush_settings_save(self) -> None:
        if self._pending_settings:
            self.settingsChanged.emit(dict(self._pending_settings))
            self._pending_settings.clear()

    def _add_presence_actions(self, menu: QMenu) -> None:
        compact = menu.addAction("الوضع المصغّر")
        compact.setCheckable(True)
        compact.setChecked(self._manual_compact)
        compact.toggled.connect(self.set_manual_compact)
        fullscreen = menu.addMenu("أثناء ملء الشاشة")
        for label, value in (
            ("إبقاء LUNA ظاهرة", "off"),
            ("إخفاء LUNA تلقائيًا", "hide"),
            ("تصغير LUNA تلقائيًا", "compact"),
        ):
            action = fullscreen.addAction(label)
            action.setCheckable(True)
            action.setChecked(self._fullscreen_behavior == value)
            action.triggered.connect(
                lambda checked=False, selected=value: self.set_fullscreen_behavior(selected)
            )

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
        self._add_appearance_actions(self._tray_menu)
        self._add_presence_actions(self._tray_menu)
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

    def show_floating(self, hide_main: bool = True, bypass_fullscreen: bool = False) -> None:
        if self._exit_requested:
            return
        if bypass_fullscreen:
            self._fullscreen_override_until = time.monotonic() + 30.0
            self._fullscreen_auto_hidden = False
        self._move_avatar_to_floating()
        self._floating.show()
        self._floating.raise_()
        if hide_main:
            self._main_window.hide()
        self.companionVisibilityChanged.emit(True)

    def show_main_window(self) -> None:
        if self._exit_requested:
            return
        self._fullscreen_auto_hidden = False
        self._floating.set_compact_mode(self._manual_compact)
        self._move_avatar_to_main()
        self._floating.hide()
        self._main_window.show()
        if self._main_window.isMaximized():
            self._main_window.showMaximized()
        self._main_window.raise_()
        self._main_window.activateWindow()
        self.companionVisibilityChanged.emit(False)

    def hide_companion(self) -> None:
        self._fullscreen_auto_hidden = False
        self._floating.hide()
        if not self._tray_available:
            # Without a notification area there must always be a visible way back.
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
        self._queue_settings_save(self._floating.settings_snapshot())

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
        self._add_appearance_actions(menu)
        self._add_presence_actions(menu)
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
        self._queue_settings_save(self._floating.settings_snapshot())
        self._settings_timer.stop()
        self._flush_settings_save()
        self._exit_requested = True
        self._fullscreen_timer.stop()
        self._main_window.removeEventFilter(self)
        if self._tray is not None:
            self._tray.hide()
        self._floating.hide()
        self._app.quit()

    def shutdown(self) -> None:
        """Persist the final companion settings and release the tray/window hooks."""
        self._queue_settings_save(self._floating.settings_snapshot())
        self._settings_timer.stop()
        self._flush_settings_save()
        self._exit_requested = True
        self._fullscreen_timer.stop()
        self._main_window.removeEventFilter(self)
        if self._tray is not None:
            self._tray.hide()
        self._floating.hide()
