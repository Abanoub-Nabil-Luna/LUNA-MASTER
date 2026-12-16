"""LUNA motion - reusable widget animation helpers (import-safe without Qt).

Every helper degrades to a silent no-op when PySide6 is missing, the widget
is gone, or anything unexpected happens, so the module is safe to import and
call from tests and from any code path.

Durations default from tokens.MOTION and are clamped to 60..300ms (the
repo's snappy-motion rule, enforced by tests/test_design_system.py).
"""
from __future__ import annotations

import os
from typing import Optional, Sequence

from .tokens import EASINGS, MOTION

MOTION_MAX_MS = 300
MOTION_MIN_MS = 60


def _motion_allowed() -> bool:
    """Return False when the user explicitly requests reduced motion."""
    return os.environ.get(
        'VEIO_REDUCE_MOTION', os.environ.get('LUNA_REDUCE_MOTION', '0')
    ) != '1'


def _clamp_ms(ms=None) -> int:
    """Clamp a duration into the safe 60..300ms window."""
    try:
        value = int(ms)
    except (TypeError, ValueError):
        value = int(MOTION.get('base', 180))
    return max(MOTION_MIN_MS, min(value, MOTION_MAX_MS))


def _ease(name: str = 'enter'):
    """QEasingCurve for a named easing from tokens.EASINGS (None without Qt)."""
    try:
        from PySide6.QtCore import QEasingCurve
        curve = QEasingCurve()
        curve.setType(getattr(QEasingCurve, EASINGS.get(name, 'OutCubic'), QEasingCurve.OutCubic))
        return curve
    except Exception:
        return None


def _shadow_color():
    """A soft shadow tint derived from the active palette (None without Qt)."""
    try:
        from PySide6.QtGui import QColor
        from .themes import palette
        color = QColor(palette().get('text', '#111111'))
        color.setAlpha(60)
        return color
    except Exception:
        return None


def fade_in(widget, ms=None, delay: int = 0, start: float = 0.0):
    """Crossfade the widget from start opacity to full. No-op without Qt."""
    if widget is None or not _motion_allowed():
        return None
    try:
        from PySide6.QtCore import QPropertyAnimation, QTimer
        from PySide6.QtWidgets import QGraphicsOpacityEffect
        duration = _clamp_ms(ms if ms is not None else MOTION['base'])
        effect = QGraphicsOpacityEffect(widget)
        effect.setOpacity(max(0.0, min(float(start), 1.0)))
        widget.setGraphicsEffect(effect)
        anim = QPropertyAnimation(effect, b'opacity', widget)
        anim.setDuration(duration)
        anim.setStartValue(effect.opacity())
        anim.setStopValue(1.0)
        curve = _ease('enter')
        if curve is not None:
            anim.setEasingCurve(curve)

        def _cleanup():
            try:
                widget.setGraphicsEffect(None)
            except Exception:
                pass

        anim.finished.connect(_cleanup)
        if delay and delay > 0:
            QTimer.singleShot(int(delay), anim.start)
        else:
            anim.start()
        return anim
    except Exception:
        return None


def slide_fade_in(widget, dy: int = 10, ms=None, delay: int = 0):
    """Fade in with a small upward settle. Movement is best-effort: layouts
    may snap the widget back into place, in which case this degrades to a
    plain fade - never an error."""
    if widget is None or not _motion_allowed():
        return None
    anim = fade_in(widget, ms=ms, delay=delay)
    if anim is None:
        return None
    try:
        from PySide6.QtCore import QPropertyAnimation, QPoint, QTimer
        pos = widget.pos()
        move = QPropertyAnimation(widget, b'pos', widget)
        move.setDuration(_clamp_ms(ms if ms is not None else MOTION['page']))
        move.setStartValue(QPoint(pos.x(), pos.y() + int(dy)))
        move.setEndValue(pos)
        curve = _ease('move')
        if curve is not None:
            move.setEasingCurve(curve)
        if delay and delay > 0:
            QTimer.singleShot(int(delay), move.start)
        else:
            move.start()
        return (anim, move)
    except Exception:
        return anim


_DEPTH_CLS = None


def _depth_filter_cls():
    """Lazily build the hover/press depth event-filter class (needs Qt)."""
    global _DEPTH_CLS
    if _DEPTH_CLS is not None:
        return _DEPTH_CLS
    from PySide6.QtCore import QEvent, QObject, QPropertyAnimation
    from PySide6.QtWidgets import QGraphicsDropShadowEffect

    class _Depth(QObject):
        """Hover lift + press sink on a widget's drop shadow (3D depth cue)."""

        def __init__(self, widget, effect, ms: int, lift: int):
            super().__init__(widget)
            self._widget = widget
            self._effect = effect
            self._ms = ms
            self._lift = max(2, int(lift))
            self._base_blur = float(effect.blurRadius())
            self._base_dy = float(effect.yOffset())
            self._last = None

        def _animate(self, blur_to: float, dy_to: float):
            anim_blur = QPropertyAnimation(self._effect, b'blurRadius', self._widget)
            anim_blur.setDuration(self._ms)
            anim_blur.setStartValue(float(self._effect.blurRadius()))
            anim_blur.setEndValue(blur_to)
            anim_blur.start()
            anim_dy = QPropertyAnimation(self._effect, b'yOffset', self._widget)
            anim_dy.setDuration(self._ms)
            anim_dy.setStartValue(float(self._effect.yOffset()))
            anim_dy.setEndValue(dy_to)
            anim_dy.start()
            self._last = (anim_blur, anim_dy)

        def eventFilter(self, obj, event):
            try:
                et = event.type()
                if et == QEvent.Enter:
                    self._animate(self._base_blur + self._lift * 3.0, self._base_dy - self._lift / 2.0)
                elif et == QEvent.Leave:
                    self._animate(self._base_blur, self._base_dy)
                elif et == QEvent.MouseButtonPress:
                    self._animate(max(4.0, self._base_blur * 0.5), self._base_dy + 2.0)
                elif et == QEvent.MouseButtonRelease:
                    self._animate(self._base_blur + self._lift * 2.0, self._base_dy)
            except Exception:
                pass
            return False

    _DEPTH_CLS = _Depth
    return _DEPTH_CLS


def attach_depth(widget, lift: int = 8, ms=None) -> bool:
    """Install hover-lift + press-sink depth on the widget. Returns success."""
    if widget is None or not _motion_allowed():
        return False
    try:
        from PySide6.QtWidgets import QGraphicsDropShadowEffect
        effect = widget.graphicsEffect()
        if not isinstance(effect, QGraphicsDropShadowEffect):
            effect = QGraphicsDropShadowEffect(widget)
            color = _shadow_color()
            if color is not None:
                effect.setColor(color)
            effect.setBlurRadius(18)
            effect.setOffset(0, 4)
            widget.setGraphicsEffect(effect)
        cls = _depth_filter_cls()
        widget.installEventFilter(
            cls(widget, effect, _clamp_ms(ms if ms is not None else MOTION['fast']), lift))
        return True
    except Exception:
        return False


def attach_rail_motion(buttons: Sequence) -> int:
    """Staggered fade-in entrance + hover depth for rail buttons."""
    count = 0
    delay_step = 40
    for index, button in enumerate(buttons or []):
        try:
            if button is None:
                continue
            fade_in(button, ms=MOTION['base'], delay=index * delay_step, start=0.0)
            attach_depth(button, lift=6)
            count += 1
        except Exception:
            continue
    return count


def install_page_transition(stack, ms=None) -> bool:
    """Fade+settle every page shown by a QStackedWidget. Returns success."""
    if stack is None:
        return False
    try:
        duration = _clamp_ms(ms if ms is not None else MOTION['page'])

        def _on_change(index):
            try:
                page = stack.widget(index)
                if page is not None:
                    slide_fade_in(page, dy=10, ms=duration)
            except Exception:
                pass

        stack.currentChanged.connect(_on_change)
        return True
    except Exception:
        return False


def breathe(widget, low: float = 0.55, ms: int = 1100):
    """Reduced-motion-aware opacity pulse for compact busy indicators."""
    import os
    if widget is None or os.environ.get("VEIO_REDUCE_MOTION", os.environ.get("LUNA_REDUCE_MOTION", "0")) == "1":
        return None
    try:
        from PySide6.QtCore import QPropertyAnimation, QEasingCurve
        from PySide6.QtWidgets import QGraphicsOpacityEffect
        effect = QGraphicsOpacityEffect(widget)
        effect.setOpacity(1.0)
        widget.setGraphicsEffect(effect)
        animation = QPropertyAnimation(effect, b"opacity", widget)
        animation.setDuration(max(400, int(ms)))
        animation.setStartValue(1.0)
        animation.setKeyValueAt(0.5, max(0.2, min(0.95, float(low))))
        animation.setEndValue(1.0)
        animation.setLoopCount(-1)
        animation.setEasingCurve(QEasingCurve.Type.InOutSine)
        animation.start()

        class _BreathHandle:
            def stop(self):
                try:
                    animation.stop()
                    if widget.graphicsEffect() is effect:
                        widget.setGraphicsEffect(None)
                except Exception:
                    pass
        return _BreathHandle()
    except Exception:
        return None
