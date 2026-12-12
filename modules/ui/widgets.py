# -*- coding: utf-8 -*-
"""عناصر الواجهة المشتركة — منتقاة حرفيًا من main.py (المرحلة 3، دفعة 2).

عقد ربط صارم مثل modules/workers/background.py: `bind(**services)` يقبل
('data_root', 'window') بالضبط ويرفض الناقص والزائد.
- data_root: جذر المشروع الذي تحته lok_data (يُمرر من main بـPath(__file__))
  — MessageInput كان يستخدم __file__ مباشرة، ونقله هنا يغيّر المسار، فصار
  مصدر الحقيقة ممررًا صراحة بنفس القيمة (سلوك مطابق تمامًا).
- window: نافذة main لتثبيت موضع ControlHud (قراءة وقت الإنشاء فقط).

عناصر منقولة حرفيًا: ControlHud, MessageInput, HeroOrbButton, QuickCard,
StateBanner, _mix_color — بلا أي تغيير سلوكي.
"""
from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

import lok_ui_kit as UI
from loky_speech import InputHistory
from PySide6.QtCore import (QAbstractAnimation, QEasingCurve, QPointF,
                            QPropertyAnimation, QRectF, Qt, QTimer, Signal)
from PySide6.QtGui import (QColor, QPainter, QPainterPath, QPen,
                           QRadialGradient, QTextCursor)
from PySide6.QtWidgets import (QDialog, QFrame, QHBoxLayout, QLabel,
                               QPushButton, QTextEdit, QToolButton,
                               QVBoxLayout)

REQUIRED = ('data_root', 'window')
_bound: dict = {}


def bind(**services) -> None:
    """يربط الخدمات المطلوبة — يرفض الناقص والزائد (fail-closed)."""
    missing = [name for name in REQUIRED if name not in services]
    extra = [name for name in services if name not in REQUIRED]
    if missing or extra:
        raise TypeError(f'ui bind: missing={missing} extra={extra}')
    global data_root, window
    data_root = services['data_root']
    window = services['window']
    _bound.update(services)


def bound() -> dict:
    """نسخة للقراءة من ما رُبط فعليًا — للفحص والاختبارات."""
    return dict(_bound)


data_root: Path | None = None
window = None

def _mix_color(base, blend, ratio):
    c1, c2 = QColor(base), QColor(blend)
    return QColor(round(c1.red() + (c2.red() - c1.red()) * ratio),
                  round(c1.green() + (c2.green() - c1.green()) * ratio),
                  round(c1.blue() + (c2.blue() - c1.blue()) * ratio))


class ControlHud(QDialog):
    """HUD عائمة صغيرة أعلى سطح المكتب تعرض تقدّم إعادة تشغيل جلسة التحكم بدون مقاطعتك."""

    def __init__(self, title: str):
        super().__init__(None)
        self.setObjectName('controlHud')
        self.setWindowTitle('VEIO — جلسة التحكم')
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground, False)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        self.hud_title = QLabel(title); self.hud_title.setObjectName('controlHudTitle')
        self.hud_title.setWordWrap(True)
        self.hud_line = QLabel('جاري التحضير…'); self.hud_line.setObjectName('controlHudLine')
        self.hud_line.setWordWrap(True)
        layout.addWidget(self.hud_title)
        layout.addWidget(self.hud_line)
        self.resize(340, 96)
        if window is not None:
            anchor = window.geometry()
            self.move(anchor.right() - self.width() - 28, anchor.bottom() - self.height() - 28)

    def update_progress(self, text: str):
        self.hud_line.setText(str(text))

    def finish(self, text: str):
        self.hud_line.setText(str(text))
        QTimer.singleShot(6000, self.close)


class MessageInput(QTextEdit):
    send_requested = Signal()
    focus_changed = Signal(bool)
    files_received = Signal(list)  # ملفات/صور اتلصقت أو اتسحبت جوه المربع

    def canInsertFromMimeData(self, source):
        return source.hasImage() or source.hasUrls() or super().canInsertFromMimeData(source)

    def insertFromMimeData(self, source):
        """لصق صورة (Ctrl+V / لقطة شاشة) أو سحب ملفات: تتحول لمرفقات بدل ما تتجاهل."""
        paths = []
        if source.hasUrls():
            paths = [u.toLocalFile() for u in source.urls() if u.isLocalFile()]
        if not paths and source.hasImage():
            try:
                image = source.imageData()
                folder = data_root / 'lok_data' / 'pasted'
                folder.mkdir(parents=True, exist_ok=True)
                target = folder / f"pasted_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}.png"
                if image is not None and image.save(str(target), 'PNG'):
                    paths = [str(target)]
            except Exception:
                paths = []
        if paths:
            self.files_received.emit(paths)
            return
        super().insertFromMimeData(source)

    def __init__(self, parent=None):
        super().__init__(parent)
        # كل فقرة تأخذ اتجاهها من لغتها: العربي يمين والإنجليزي شمال (مثل ChatGPT/Claude).
        try:
            option = self.document().defaultTextOption()
            option.setTextDirection(Qt.LayoutDirectionAuto)
            self.document().setDefaultTextOption(option)
        except Exception:
            pass
        self.history = InputHistory()
        self._min_input_height = 40
        self._max_input_height = 168
        self.setMinimumHeight(self._min_input_height)
        self.setMaximumHeight(self._max_input_height)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.textChanged.connect(self.adjust_input_height)
        self.document().documentLayout().documentSizeChanged.connect(
            lambda _size: self.adjust_input_height()
        )
        self.adjust_input_height()

    def adjust_input_height(self):
        # يبدأ صغيرًا، ثم يتمدد مع عدد الأسطر حتى الحد الأقصى؛ بعدها يظهر التمرير.
        document_height = self.document().documentLayout().documentSize().height()
        margins = self.contentsMargins()
        desired_height = int(document_height + margins.top() + margins.bottom() + 18)
        target_height = max(self._min_input_height, min(self._max_input_height, desired_height))
        if self.height() != target_height:
            self.setFixedHeight(target_height)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.adjust_input_height()

    def focusInEvent(self, event):
        super().focusInEvent(event)
        self.focus_changed.emit(True)

    def focusOutEvent(self, event):
        super().focusOutEvent(event)
        self.focus_changed.emit(False)

    def _set_text_end(self, text):
        self.setPlainText(text)
        cursor = self.textCursor(); cursor.movePosition(QTextCursor.End); self.setTextCursor(cursor)

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key_Return, Qt.Key_Enter) and not (event.modifiers() & Qt.ShiftModifier):
            self.send_requested.emit()
            return
        if not (event.modifiers() & (Qt.ShiftModifier | Qt.ControlModifier | Qt.AltModifier)):
            cursor = self.textCursor()
            # ↑ في أول سطر: رسالتك اللي فاتت. ↓ في آخر سطر: اللي بعدها (أو مسودتك).
            if event.key() == Qt.Key_Up and cursor.blockNumber() == 0 and not cursor.hasSelection():
                previous = self.history.prev(self.toPlainText())
                if previous is not None:
                    self._set_text_end(previous)
                return
            if event.key() == Qt.Key_Down and cursor.blockNumber() == self.document().blockCount() - 1 and self.history.pos is not None:
                following = self.history.next()
                if following is not None:
                    self._set_text_end(following)
                return
            if event.key() == Qt.Key_Escape and self.toPlainText():
                self.clear(); self.history.pos = None
                return
        super().keyPressEvent(event)


class HeroOrbButton(QPushButton):
    """A lightweight, custom-painted listening orb for the LUNA home screen."""

    def __init__(self, parent=None):
        super().__init__('', parent)
        self.setObjectName('heroOrb')
        self.setCheckable(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setAccessibleName('تشغيل أو إيقاف كلمة تنشيط LUNA')
        self.setToolTip('تشغيل أو إيقاف الاستماع لكلمة تنشيط LUNA')
        self.setFocusPolicy(Qt.StrongFocus)
        self.setFixedSize(126, 126)

    def paintEvent(self, event):
        del event
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setRenderHint(QPainter.TextAntialiasing, True)

        side = float(min(self.width(), self.height()))
        cx = self.width() / 2.0
        cy = self.height() / 2.0
        pressed = self.isDown()
        active = self.isChecked()
        hover = self.underMouse()

        pal = UI.PALETTE
        accent, strong, dim = pal['accent'], pal['accent_strong'], pal['accent_dim']
        c_accent = QColor(accent)
        accent_dark = QColor(dim)

        # Wide, very soft bloom around the glass sphere (follows the theme accent).
        bloom = QRadialGradient(QPointF(cx, cy), side * 0.49)
        bloom.setColorAt(0.00, QColor(c_accent.red(), c_accent.green(), c_accent.blue(), 74 if active else 54))
        bloom.setColorAt(0.48, QColor(c_accent.red(), c_accent.green(), c_accent.blue(), 30))
        bloom.setColorAt(1.00, QColor(c_accent.red(), c_accent.green(), c_accent.blue(), 0))
        painter.setPen(Qt.NoPen)
        painter.setBrush(bloom)
        painter.drawEllipse(QRectF(0, 0, side, side))

        radius = side * (0.335 if pressed else 0.35)
        sphere_rect = QRectF(cx - radius, cy - radius, radius * 2, radius * 2)

        # Fine outer orbit and inner glass rim.
        painter.setBrush(Qt.NoBrush)
        painter.setPen(QPen(QColor(c_accent.red(), c_accent.green(), c_accent.blue(), 90), 1.15))
        painter.drawEllipse(QRectF(cx - radius * 1.22, cy - radius * 1.22,
                                   radius * 2.44, radius * 2.44))

        # LUNA moon: a crescent while idle, a full pearl moon while listening.
        white = '#FFFFFF'
        disc = QPainterPath(); disc.addEllipse(sphere_rect)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(255, 255, 255, 22))      # earthshine on the unlit side
        painter.drawPath(disc)
        if active:
            lit = disc
        else:
            shade = QPainterPath()
            shade.addEllipse(sphere_rect.translated(radius * (0.50 if hover else 0.62), -radius * 0.14))
            lit = disc.subtracted(shade)
        moon_fill = QRadialGradient(QPointF(cx - radius * 0.30, cy - radius * 0.38), radius * 1.75)
        moon_fill.setColorAt(0.00, QColor(white))
        moon_fill.setColorAt(0.30, QColor(_mix_color(white, strong, 0.45)))
        moon_fill.setColorAt(0.75, QColor(_mix_color(strong, accent, 0.55)))
        moon_fill.setColorAt(1.00, QColor(accent))
        painter.setBrush(moon_fill)
        painter.drawPath(lit)
        if active:  # soft maria on the full moon
            painter.setBrush(QColor(accent_dark.red(), accent_dark.green(), accent_dark.blue(), 46))
            for dx, dy, r in ((-0.30, -0.18, 0.17), (0.22, 0.10, 0.22), (-0.08, 0.34, 0.11)):
                painter.drawEllipse(QPointF(cx + radius * dx, cy + radius * dy), radius * r, radius * r)
        painter.setBrush(Qt.NoBrush)
        painter.setPen(QPen(QColor(255, 255, 255, 70), 1.0))
        painter.drawPath(disc)

        if active:
            painter.setPen(QPen(QColor('#FFFFFF'), 2.2))
            painter.setBrush(Qt.NoBrush)
            painter.drawEllipse(QRectF(cx + radius * 0.56, cy + radius * 0.48, 10, 10))
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(pal['ok']))
            painter.drawEllipse(QRectF(cx + radius * 0.56, cy + radius * 0.48, 10, 10))

        if self.hasFocus():
            painter.setBrush(Qt.NoBrush)
            painter.setPen(QPen(QColor(strong), 1.4, Qt.DashLine))
            painter.drawEllipse(QRectF(2, 2, side - 4, side - 4))
        painter.end()


class QuickCard(QFrame):
    def __init__(self, on_click, parent=None):
        super().__init__(parent)
        self.setObjectName('quickCard')
        self.setCursor(Qt.PointingHandCursor)
        self._on_click = on_click

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and callable(self._on_click):
            self._on_click()
        super().mouseReleaseEvent(event)


class StateBanner(QFrame):
    """Soft non-blocking status banner (loading/empty/error/success/confirm)."""

    STATES = ('loading', 'empty', 'error', 'success', 'confirm')
    _GLYPHS = {'loading': '\u25cc', 'empty': '\u2726', 'error': '\u2715', 'success': '\u2713', 'confirm': '?'}

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName('stateBanner')
        self.setProperty('bannerState', 'empty')
        row = QHBoxLayout(self); row.setContentsMargins(14, 9, 10, 9); row.setSpacing(10)
        self._icon = QLabel('\u2726'); self._icon.setObjectName('stateBannerIcon')
        self._title = QLabel(''); self._title.setObjectName('stateBannerTitle')
        self._message = QLabel(''); self._message.setObjectName('stateBannerMessage'); self._message.setWordWrap(True)
        close_button = QToolButton(); close_button.setObjectName('stateBannerClose'); close_button.setText('\u2715')
        close_button.setFixedSize(24, 24); close_button.setCursor(Qt.PointingHandCursor)
        close_button.setToolTip('\u0625\u062e\u0641\u0627\u0621')
        close_button.clicked.connect(self.dismiss)
        for widget in (self._icon, self._title, self._message):
            row.addWidget(widget)
        row.addStretch(1)
        row.addWidget(close_button)
        self.hide()
        self._timer = QTimer(self); self._timer.setSingleShot(True); self._timer.timeout.connect(self.dismiss)
        self._reveal = None

    def show_state(self, state, title, message='', timeout_ms=None):
        state = state if state in self.STATES else 'empty'
        self.setProperty('bannerState', state)
        self._icon.setText(self._GLYPHS[state])
        self._title.setText(str(title))
        self._message.setText(str(message)); self._message.setVisible(bool(message))
        for widget in (self, self._icon, self._title, self._message):
            widget.style().unpolish(widget); widget.style().polish(widget)
        self._timer.stop()
        if timeout_ms:
            self._timer.start(int(timeout_ms))
        if not self.isVisible() and os.environ.get('VEIO_REDUCE_MOTION', os.environ.get('LUNA_REDUCE_MOTION', '0')) != '1':
            self.setMaximumHeight(0); self.show()
            self._reveal = QPropertyAnimation(self, b'maximumHeight', self)
            self._reveal.setDuration(160); self._reveal.setStartValue(0)
            self._reveal.setEndValue(max(1, self.sizeHint().height()))
            self._reveal.setEasingCurve(QEasingCurve.Type.OutCubic)
            self._reveal.start(QAbstractAnimation.DeletionPolicy.DeleteWhenStopped)
        else:
            self.show(); self.setMaximumHeight(16777215)

    def dismiss(self):
        self._timer.stop(); self.hide()


class _WorkspaceParts:
    def __init__(self, page, actions, body):
        self.page = page
        self.actions = actions
        self.body = body
