"""Glass chat chrome: status, one-message actions, attachment chips and rail controller.

This module contains presentation only. Main.py remains the owner of file handling,
permissions, routing, memory, and agent execution.
"""
from __future__ import annotations

import os

from PySide6.QtCore import (
    QAbstractAnimation, QEvent, QObject, QParallelAnimationGroup,
    QPropertyAnimation, QEasingCurve, Qt, QTimer,
)
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QMenu, QPushButton, QWidget

from . import line_icons
from .accessibility import AccessibilityContract, apply_accessibility_contract


_STATUS_AR = {
    "ready": "جاهزة", "thinking": "تفكّر…", "searching": "تبحث…",
    "reading": "تقرأ…", "planning": "تخطّط…", "executing": "تنفّذ…",
    "waiting": "بانتظار تأكيدك", "completed": "اكتملت", "failed": "فشلت",
}
_STATUS_EN = {
    "ready": "Ready", "thinking": "Thinking…", "searching": "Searching…",
    "reading": "Reading…", "planning": "Planning…", "executing": "Executing…",
    "waiting": "Waiting for confirmation", "completed": "Completed", "failed": "Failed",
}
_BUSY = frozenset({"thinking", "searching", "reading", "planning", "executing"})


def reduced_motion() -> bool:
    return os.environ.get("VEIO_REDUCE_MOTION", os.environ.get("LUNA_REDUCE_MOTION", "0")) == "1"


class LunaStatusPill(QLabel):
    """Compact, live status indicator for LUNA in the app header."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("lunaStatus")
        self._state = "ready"
        self._rtl = True
        self._hint = None
        self._breath = None
        self._reset_timer = QTimer(self)
        self._reset_timer.setSingleShot(True)
        self._reset_timer.timeout.connect(self._settle)
        self.set_state("ready")

    def state(self) -> str:
        return self._state

    def set_rtl(self, rtl: bool) -> None:
        self._rtl = bool(rtl)
        self.set_state(self._state)

    def hint(self, state: str) -> None:
        self._hint = state if state in _BUSY else None

    def set_state(self, state: str) -> None:
        if state not in _STATUS_AR:
            state = "ready"
        self._state = state
        labels = _STATUS_AR if self._rtl else _STATUS_EN
        self.setText("●  " + labels[state])
        apply_accessibility_contract(
            self,
            AccessibilityContract(
                name="حالة LUNA: " + labels[state],
                description="الحالة الحالية للمساعدة الذكية",
                role="status",
                focusable=False,
            ),
        )
        self.setProperty("state", state)
        self.style().unpolish(self)
        self.style().polish(self)
        self._reset_timer.stop()
        self._pulse(state in _BUSY)
        if state in ("completed", "failed"):
            self._reset_timer.start(3200 if state == "completed" else 6000)

    def _pulse(self, enabled: bool) -> None:
        handle = self._breath
        if enabled and handle is None:
            try:
                from luna_design.motion import breathe
                self._breath = breathe(self)
            except Exception:
                self._breath = None
        elif not enabled and handle is not None:
            try:
                handle.stop()
            finally:
                self._breath = None

    def busy(self, enabled: bool) -> None:
        if enabled:
            self.set_state(self._hint or "thinking")
            self._hint = None
        elif self._state in _BUSY:
            self.set_state("ready")

    def _settle(self) -> None:
        if self._state in ("completed", "failed"):
            self.set_state("ready")


class PlusMenu:
    """Composer '+' menu; toggles affect one message only and reset after send."""

    def __init__(self, owner: QWidget, *, attach_files, attach_images, generate_image,
                 study_tools=None, live_voice=None, extra_tools=None, on_change=None,
                 icon_color: str = "#c3c8ee"):
        self.flags = {"team": False, "memory": True, "web": False}
        self._on_change = on_change
        self._actions = {}
        self._icon_actions = []
        self._icon_color = icon_color
        self.menu = QMenu(owner)
        self.menu.setObjectName("composerMenu")
        self.menu.setToolTipsVisible(True)

        def add(text, callback, tip="", icon=None):
            action = QAction(text, self.menu)
            if icon:
                self._icon_actions.append((action, icon))
            if tip:
                action.setToolTip(tip)
            apply_accessibility_contract(
                action,
                AccessibilityContract(name=text, description=tip or text, role="menu_item", focusable=False),
            )
            action.triggered.connect(lambda checked=False, cb=callback: cb())
            self.menu.addAction(action)
            return action

        def toggle(key, text, tip, checked, icon):
            action = QAction(text, self.menu)
            action.setCheckable(True)
            action.setChecked(checked)
            action.setToolTip(tip)
            apply_accessibility_contract(
                action,
                AccessibilityContract(name=text, description=tip, role="menu_item", focusable=False),
            )
            action.toggled.connect(lambda value, k=key: self._toggled(k, value))
            self._icon_actions.append((action, icon))
            self.menu.addAction(action)
            self._actions[key] = action

        add("إرفاق ملفات", attach_files, "اختيار ملفات من الجهاز", "file")
        add("رفع صور", attach_images, "إرفاق صور للمحادثة", "image")
        add("توليد صورة", generate_image, "إدراج أمر توليد صورة في مربع الكتابة", "sparkle")
        self.menu.addSeparator()
        toggle("team", "فريق الوكلاء", "تنسيق متعدد الوكلاء لهذه الرسالة فقط", False, "team")
        toggle("memory", "استخدام الذاكرة", "إيقاف/تشغيل الاسترجاع لهذه الرسالة فقط؛ لا يحذف الذكريات", True, "memory")
        toggle("web", "بحث على الويب", "بحث حقيقي مع المصادر لهذه الرسالة", False, "globe")
        more = self.menu.addMenu("أدوات أخرى")
        more.setObjectName("composerMenu")
        self._icon_actions.append((more.menuAction(), "more"))
        apply_accessibility_contract(
            more.menuAction(),
            AccessibilityContract(name="أدوات أخرى", description="أدوات إضافية لصندوق الكتابة", role="menu_item", focusable=False),
        )
        added = False
        for text, callback in (("أدوات الدراسة", study_tools), ("محادثة صوتية مباشرة", live_voice)):
            if callback is not None:
                action = QAction(text, more)
                action.triggered.connect(lambda checked=False, cb=callback: cb())
                more.addAction(action)
                added = True
        for text, callback in extra_tools or ():
            action = QAction(text, more)
            action.triggered.connect(lambda checked=False, cb=callback: cb())
            more.addAction(action)
            added = True
        if not added:
            more.menuAction().setVisible(False)
        self.refresh_icons(icon_color)
        self.menu.aboutToShow.connect(self._fade_in)

    def _toggled(self, key: str, value: bool) -> None:
        self.flags[key] = bool(value)
        if self._on_change:
            self._on_change(dict(self.flags))

    def refresh_icons(self, color: str) -> None:
        self._icon_color = color
        for action, name in self._icon_actions:
            icon = line_icons.line_icon(name, color, 18)
            if icon is not None:
                action.setIcon(icon)

    def _fade_in(self) -> None:
        if reduced_motion():
            return
        try:
            animation = QPropertyAnimation(self.menu, b"windowOpacity", self.menu)
            animation.setDuration(140)
            animation.setStartValue(0.0)
            animation.setEndValue(1.0)
            animation.setEasingCurve(QEasingCurve.Type.OutCubic)
            animation.start(QAbstractAnimation.DeletionPolicy.DeleteWhenStopped)
        except Exception:
            pass

    def reset(self) -> None:
        for key, value in (("team", False), ("memory", True), ("web", False)):
            action = self._actions.get(key)
            if action is not None and action.isChecked() != value:
                action.blockSignals(True)
                action.setChecked(value)
                action.blockSignals(False)
            self.flags[key] = value
        if self._on_change:
            self._on_change(dict(self.flags))

    def popup_below(self, button: QWidget) -> None:
        size = self.menu.sizeHint()
        point = button.mapToGlobal(button.rect().topLeft())
        point.setY(point.y() - size.height() - 8)
        self.menu.popup(point)

    def active_summary(self) -> str:
        labels = []
        if self.flags["web"]:
            labels.append("ويب")
        if self.flags["team"]:
            labels.append("فريق")
        if not self.flags["memory"]:
            labels.append("بدون ذاكرة")
        return "، ".join(labels)


class AttachmentChips(QWidget):
    """Small, removable chips for the attachments already held by chat_runtime."""

    def __init__(self, on_remove, parent=None):
        super().__init__(parent)
        self.setObjectName("attachChips")
        self._on_remove = on_remove
        self.icon_color = "#c3c8ee"
        self._row = QHBoxLayout(self)
        self._row.setContentsMargins(4, 0, 4, 0)
        self._row.setSpacing(6)
        self.hide()

    def refresh(self, items) -> None:
        while self._row.count():
            item = self._row.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        for attachment in items or ():
            name = str(attachment.get("name", "ملف"))
            short = name if len(name) <= 26 else name[:23] + "…"
            button = QPushButton(f"{short}   ✕")
            icon_name = "image" if attachment.get("kind") == "image" else "file"
            line_icons.apply_icon(button, icon_name, self.icon_color, 16)
            button.setObjectName("attachChip")
            button.setCursor(Qt.PointingHandCursor)
            button.setProperty("veioI18nSkipText", True)
            apply_accessibility_contract(
                button,
                AccessibilityContract(
                    name=f"إزالة المرفق: {name[:140]}",
                    description="إزالة هذا الملف من الرسالة الحالية",
                    tooltip=f"{name} — اضغط للإزالة",
                    role="attachment",
                ),
            )
            button.clicked.connect(lambda checked=False, item=attachment: self._on_remove(item))
            self._row.addWidget(button)
        if self._row.count():
            self._row.addStretch(1)
        self.setVisible(bool(items))


class RailController(QObject):
    """Collapsible, hover-expandable rail with a blurred backdrop while floating."""

    EXPANDED = 216
    COLLAPSED = 68
    KEYS = {"collapsed": "sidebar_collapsed", "hover": "sidebar_hover",
            "opacity": "sidebar_opacity", "blur": "sidebar_blur"}

    def __init__(self, rail: QFrame, buttons, hide_when_collapsed, state: dict, save, style_qss):
        super().__init__(rail)
        self.rail = rail
        self.buttons = list(buttons)
        self.hide_when_collapsed = list(hide_when_collapsed)
        self.state = state
        self.save = save
        self.style_qss = style_qss
        self._hover_open = False
        self._group = None
        self._floating = False
        self._placeholder = None
        self._dock_index = -1
        self._backdrop = None
        self.backdrop_style = None
        # Hiding the rail briefly while capturing its parent must not be
        # interpreted as a user pointer-leave event that closes hover mode.
        self._refreshing_backdrop = False
        rail.installEventFilter(self)
        self.apply_style()
        self._apply(self.is_collapsed(), animate=False)

    def is_collapsed(self) -> bool:
        return bool(self.state.get(self.KEYS["collapsed"], False))

    def hover_enabled(self) -> bool:
        return bool(self.state.get(self.KEYS["hover"], False))

    def opacity(self) -> int:
        return max(30, min(100, int(self.state.get(self.KEYS["opacity"], 72))))

    def blur(self) -> int:
        return max(0, min(100, int(self.state.get(self.KEYS["blur"], 40))))

    def _put(self, key, value) -> None:
        self.state[self.KEYS[key]] = value
        try:
            self.save()
        except Exception:
            pass

    def toggle(self) -> None:
        self.set_collapsed(not self.is_collapsed())

    def set_collapsed(self, value: bool) -> None:
        self._put("collapsed", bool(value))
        self._hover_open = False
        self._apply(bool(value))

    def set_hover(self, enabled: bool) -> None:
        self._put("hover", bool(enabled))
        if enabled and not self.is_collapsed():
            self.set_collapsed(True)
            return
        if not enabled and (self._hover_open or self._floating):
            self._hover_open = False
            if self._floating:
                self._float_close()
            else:
                self._apply(self.is_collapsed())

    def set_opacity(self, value: int) -> None:
        self._put("opacity", int(value))
        self.apply_style()
        self._refresh_backdrop()

    def set_blur(self, value: int) -> None:
        self._put("blur", int(value))
        self.apply_style()
        self._refresh_backdrop()

    def apply_style(self) -> None:
        try:
            self.rail.setStyleSheet(self.style_qss(self.opacity(), self.blur()))
        except Exception:
            pass

    def eventFilter(self, obj, event):
        if (
            obj is self.rail
            and not self._refreshing_backdrop
            and self.hover_enabled()
            and self.is_collapsed()
        ):
            if event.type() == QEvent.Enter and not self._hover_open:
                self._hover_open = True
                if not self._float_open():
                    self._apply(False)
            elif event.type() == QEvent.Leave and self._hover_open:
                self._hover_open = False
                if self._floating:
                    self._float_close()
                else:
                    self._apply(True)
        return False

    def _set_labels(self, collapsed: bool) -> None:
        for button, glyph, label in self.buttons:
            if button.property("lineIcon"):
                button.setText("" if collapsed else "  " + label)
                button.setToolButtonStyle(Qt.ToolButtonIconOnly if collapsed else Qt.ToolButtonTextBesideIcon)
            else:
                button.setText(glyph if collapsed else f"{glyph}   {label}")
            apply_accessibility_contract(
                button,
                AccessibilityContract(
                    name=str(label),
                    description="الانتقال إلى صفحة " + str(label),
                    tooltip=str(label) if collapsed else "",
                    role="navigation",
                ),
            )
        for widget in self.hide_when_collapsed:
            widget.setVisible(not collapsed)

    def _animate_width(self, target: int, on_done=None, animate: bool = True) -> None:
        if self._group is not None:
            self._group.stop()
            self._group = None
        if not animate or reduced_motion() or not self.rail.isVisible():
            self.rail.setFixedWidth(target)
            if on_done:
                on_done()
            return
        group = QParallelAnimationGroup(self)
        for prop in (b"minimumWidth", b"maximumWidth"):
            animation = QPropertyAnimation(self.rail, prop, group)
            animation.setDuration(180)
            animation.setStartValue(self.rail.width())
            animation.setEndValue(target)
            animation.setEasingCurve(QEasingCurve.Type.OutCubic)
            group.addAnimation(animation)
        if on_done:
            group.finished.connect(on_done)
        self._group = group
        group.start()

    def _apply(self, collapsed: bool, animate: bool = True) -> None:
        if self._floating:
            self._dock()
        self._set_labels(collapsed)
        self._animate_width(self.COLLAPSED if collapsed else self.EXPANDED, animate=animate)

    def _float_open(self) -> bool:
        try:
            if not self._floating:
                parent = self.rail.parentWidget()
                layout = parent.layout() if parent is not None else None
                if layout is None or layout.indexOf(self.rail) < 0 or not self.rail.isVisible():
                    return False
                geometry = self.rail.geometry()
                index = layout.indexOf(self.rail)
                placeholder = QWidget(parent)
                placeholder.setFixedWidth(self.rail.width())
                layout.insertWidget(index, placeholder)
                layout.removeWidget(self.rail)
                layout.activate()
                self._placeholder, self._dock_index, self._floating = placeholder, index, True
                self.rail.setFixedHeight(geometry.height())
                self.rail.setGeometry(geometry)
                self._make_backdrop(parent, geometry)
            self.rail.raise_()
            self._set_labels(False)
            self._animate_width(self.EXPANDED)
            return True
        except Exception:
            self._dock()
            return False

    def _float_close(self) -> None:
        self._set_labels(True)
        self._animate_width(self.COLLAPSED, on_done=self._dock_if_closed)

    def _dock_if_closed(self) -> None:
        if self._floating and not self._hover_open:
            self._dock()

    def _refresh_backdrop(self) -> None:
        """Rebuild the floating snapshot after opacity/blur preferences change."""
        if not self._floating:
            return
        parent = self.rail.parentWidget()
        if parent is not None:
            self._make_backdrop(parent, self.rail.geometry())

    def _make_backdrop(self, parent, geometry) -> None:
        self._refreshing_backdrop = True
        try:
            if self._backdrop is not None:
                self._backdrop.hide()
                self._backdrop.deleteLater()
                self._backdrop = None
            from PySide6.QtCore import QRect
            from PySide6.QtGui import QColor, QPainter, QPixmap
            from PySide6.QtWidgets import QLabel
            from luna_design.blur import blur_pixmap
            self.rail.hide()
            snapshot = parent.grab(QRect(geometry.x(), geometry.y(), self.EXPANDED, geometry.height()))
            self.rail.show()
            blurred = blur_pixmap(snapshot, self.blur())
            veil_hex, border_hex = self.backdrop_style() if self.backdrop_style else ("#101018", "#3a3a50")
            result = QPixmap(blurred)
            painter = QPainter(result)
            veil = QColor(veil_hex)
            veil.setAlpha(int(255 * (0.35 + 0.60 * self.opacity() / 100.0)))
            painter.fillRect(result.rect(), veil)
            border = QColor(border_hex)
            border.setAlpha(150)
            painter.setPen(border)
            painter.drawLine(result.width() - 1, 0, result.width() - 1, result.height())
            painter.end()
            label = QLabel(self.rail)
            label.setObjectName("railBackdrop")
            label.setStyleSheet("background: transparent; border: none;")
            label.setAttribute(Qt.WA_TransparentForMouseEvents, True)
            label.setPixmap(result)
            label.setGeometry(0, 0, self.EXPANDED, geometry.height())
            label.lower()
            label.show()
            self._backdrop = label
        except Exception:
            self._backdrop = None
            try:
                self.rail.show()
            except Exception:
                pass
        finally:
            self._refreshing_backdrop = False

    def _dock(self) -> None:
        if not self._floating:
            return
        if self._group is not None:
            self._group.stop()
            self._group = None
        try:
            if self._backdrop is not None:
                self._backdrop.deleteLater()
                self._backdrop = None
            parent = self.rail.parentWidget()
            layout = parent.layout() if parent is not None else None
            if layout is not None:
                index = layout.indexOf(self._placeholder) if self._placeholder is not None else -1
                if self._placeholder is not None:
                    layout.removeWidget(self._placeholder)
                    self._placeholder.deleteLater()
                layout.insertWidget(index if index >= 0 else max(0, self._dock_index), self.rail)
            self._placeholder = None
            self.rail.setMinimumHeight(0)
            self.rail.setMaximumHeight(16777215)
            self.rail.setFixedWidth(self.COLLAPSED)
        finally:
            self._floating = False


def share_text(messages) -> str:
    lines = []
    for item in messages or ():
        sender = str(item.get("sender", ""))
        who = "أنت" if sender in ("أنت", "أنت (صوت)") else (
            "LUNA" if sender in ("LOKY", "LOK", "LUNA") else sender)
        lines.append(f"{who}: {item.get('message', '')}")
    return "\n\n".join(lines)
