"""Rounded Qt chat transcript with hover-only native message actions.

Rendering, persistence, speech, and permissions remain owned by main.py.
This widget only provides the visual message surface and forwards action URLs.
"""
from __future__ import annotations

from math import ceil
from PySide6.QtCore import QEvent, Qt, QUrl, Signal, QTimer
from PySide6.QtGui import QCursor
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QScrollArea, QSizePolicy, QToolButton,
    QVBoxLayout, QTextBrowser, QWidget,
)
from luna_design.message_meta import format_time


class MessageBubble(QFrame):
    link_clicked = Signal(QUrl)

    def __init__(self, html, *, sender="LOKY", index=None, can_regen=False,
                 timestamp="", parent=None):
        super().__init__(parent)
        self._user = sender in {"أنت", "أنت (صوت)"}
        self._index = index
        self.setObjectName("userMessageBubble" if self._user else "assistantMessageBubble")
        self.setProperty("sender", str(sender))
        self.setFocusPolicy(Qt.StrongFocus)
        self.setAttribute(Qt.WA_Hover, True)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)

        root = QVBoxLayout(self)
        root.setContentsMargins(10, 8, 10, 8)
        root.setSpacing(4)
        self.browser = QTextBrowser(self)
        self.browser.setObjectName("messageBody")
        self.browser.setFrameShape(QFrame.NoFrame)
        self.browser.setOpenLinks(False)
        self.browser.setOpenExternalLinks(False)
        self.browser.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.browser.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.browser.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.browser.setStyleSheet("QTextBrowser#messageBody { background: transparent; border: none; padding: 0; }")
        self.browser.setHtml(str(html or ""))
        self.browser.anchorClicked.connect(self.link_clicked.emit)
        root.addWidget(self.browser)

        footer = QHBoxLayout()
        footer.setContentsMargins(2, 0, 2, 0)
        footer.setSpacing(4)
        footer.addStretch(1)
        self.time_label = QLabel(format_time(timestamp, rtl=True) if timestamp else "")
        self.time_label.setObjectName("messageTimestamp")
        self.time_label.setVisible(bool(timestamp))
        footer.addWidget(self.time_label)

        self.actions = QWidget(self)
        self.actions.setObjectName("messageActionToolbar")
        action_row = QHBoxLayout(self.actions)
        action_row.setContentsMargins(0, 0, 0, 0)
        action_row.setSpacing(3)
        self._buttons = []
        if sender == "LOKY" and index is not None:
            self._add_action(action_row, "نسخ", "copy", "copy")
            self._add_action(action_row, "استماع", "speaker", "speak")
            if can_regen:
                self._add_action(action_row, "إعادة التوليد", "refresh", "regen")
        self.actions.hide()
        footer.addWidget(self.actions)
        root.addLayout(footer)

        for widget in (self, self.browser, self.actions, *self._buttons):
            widget.installEventFilter(self)
            widget.setAttribute(Qt.WA_Hover, True)
        self.browser.document().documentLayout().documentSizeChanged.connect(self._fit_body)
        QTimer.singleShot(0, self._fit_body)

    def _add_action(self, layout, label, icon_name, command):
        from modules.ui.line_icons import apply_icon
        button = QToolButton(self.actions)
        button.setObjectName("messageActionButton")
        button.setToolTip(label)
        button.setAccessibleName(label)
        button.setCursor(Qt.PointingHandCursor)
        button.setFixedSize(30, 28)
        try:
            color = button.palette().color(button.foregroundRole()).name()
            apply_icon(button, icon_name, color, 16)
        except Exception:
            button.setText({"copy": "⧉", "speaker": "◖))", "refresh": "↻"}.get(icon_name, "•"))
        button.clicked.connect(lambda _checked=False, action=command: self._emit_action(action))
        layout.addWidget(button)
        self._buttons.append(button)

    def _emit_action(self, command):
        if self._index is not None:
            self.link_clicked.emit(QUrl(f"act://{command}/{int(self._index)}"))

    def _fit_body(self, *_args):
        try:
            width = max(220, self.browser.viewport().width())
            self.browser.document().setTextWidth(width)
            height = max(30, ceil(self.browser.document().documentLayout().documentSize().height()) + 6)
            if self.browser.minimumHeight() != height or self.browser.maximumHeight() != height:
                self.browser.setMinimumHeight(height)
                self.browser.setMaximumHeight(height)
        except Exception:
            self.browser.setMinimumHeight(48)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        QTimer.singleShot(0, self._fit_body)

    def eventFilter(self, watched, event):
        if event.type() in (QEvent.Enter, QEvent.HoverEnter, QEvent.FocusIn):
            if self._buttons:
                self.actions.show()
        elif event.type() in (QEvent.Leave, QEvent.HoverLeave, QEvent.FocusOut):
            cursor = self.mapFromGlobal(QCursor.pos())
            focused = self.hasFocus() or any(button.hasFocus() for button in self._buttons)
            if not self.rect().contains(cursor) and not focused:
                self.actions.hide()
        return super().eventFilter(watched, event)


class ChatTranscript(QWidget):
    """Scrollable message list with compatibility methods used by main.py."""
    anchorClicked = Signal(QUrl)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("chatTranscript")
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        self.scroll = QScrollArea(self)
        self.scroll.setObjectName("chatTranscriptScroll")
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll.setStyleSheet("QScrollArea#chatTranscriptScroll { background: transparent; border: none; }")
        self.body = QWidget()
        self.body.setObjectName("chatTranscriptBody")
        self.body.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)
        self.messages = QVBoxLayout(self.body)
        self.messages.setContentsMargins(8, 8, 8, 16)
        self.messages.setSpacing(10)
        self._rows = []
        self.messages.addStretch(1)
        self.scroll.setWidget(self.body)
        root.addWidget(self.scroll)

    def _bubble_width(self):
        return max(280, int(self.scroll.viewport().width() * 0.90))

    def _resize_bubbles(self):
        maximum = self._bubble_width()
        for row in self._rows:
            bubble = row.findChild(MessageBubble)
            if bubble is not None:
                bubble.setMaximumWidth(maximum)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        QTimer.singleShot(0, self._resize_bubbles)

    def setOpenLinks(self, enabled):
        del enabled

    def setOpenExternalLinks(self, enabled):
        del enabled

    def verticalScrollBar(self):
        return self.scroll.verticalScrollBar()

    def append(self, html):
        self.append_message(html)

    def append_message(self, html, *, sender="LOKY", index=None, can_regen=False, timestamp=""):
        if self.messages.count():
            self.messages.takeAt(self.messages.count() - 1)
        row = QWidget(self.body)
        row.setObjectName("chatMessageRow")
        row_layout = QHBoxLayout(row)
        row_layout.setContentsMargins(0, 0, 0, 0)
        row_layout.setSpacing(0)
        bubble = MessageBubble(
            html, sender=sender, index=index, can_regen=can_regen,
            timestamp=timestamp, parent=row,
        )
        bubble.setMaximumWidth(self._bubble_width())
        bubble.link_clicked.connect(self.anchorClicked.emit)
        is_user = sender in {"أنت", "أنت (صوت)"}
        if is_user:
            row_layout.addStretch(1)
            row_layout.addWidget(bubble)
        else:
            row_layout.addWidget(bubble)
            row_layout.addStretch(1)
        self.messages.addWidget(row)
        self._rows.append(row)
        self.messages.addStretch(1)
        return bubble

    def clear(self):
        self._rows.clear()
        while self.messages.count():
            item = self.messages.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        self.messages.addStretch(1)

    def count_messages(self):
        return len(self._rows)
