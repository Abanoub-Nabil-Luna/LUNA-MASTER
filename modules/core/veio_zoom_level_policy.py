# -*- coding: utf-8 -*-
"""سياسة مستويات التكبير (S-ADJ) — خطوات تكبير محددة للواجهة.

التكبير الحر يكسر التصميم؛ هذه السياسة تقيد التكبير على درجات
معلنة (50%..300%)، تقرر الخطوة التالية/السابقة، وتعيد ضبط 100%
— حتمية بلا I/O.

العقد:
- الدرجات: (50, 67, 75, 80, 90, 100, 110, 125, 150, 175, 200, 250, 300).
- zoom_in/zoom_out يتحركان على الدرجات مع التثبيت عند الطرفين (لا لف).
- قيمة بين درجتين تُقرَّب لأقرب درجة؛ خارج المدى يرفض.
- reset يعيد 100 دائمًا.
"""
from __future__ import annotations

__all__ = ["ZoomError", "zoom_in", "zoom_out", "snap_to_level", "LEVELS", "DEFAULT_LEVEL"]

LEVELS = (50, 67, 75, 80, 90, 100, 110, 125, 150, 175, 200, 250, 300)
DEFAULT_LEVEL = 100


class ZoomError(ValueError):
    """مستوى تكبير غير صالح — رسائل عربية."""


def _validate_percent(value: object) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or not (25 <= value <= 400):
        raise ZoomError(f"نسبة تكبير بين 25 و400: {value!r}")
    return value


def snap_to_level(value: object) -> int:
    """أقرب درجة مسموحة — خارج المدى يرفض، الدرجات نفسها تمر."""
    percent = _validate_percent(value)
    if percent in LEVELS:
        return percent
    return min(LEVELS, key=lambda level: (abs(level - percent), level))


def zoom_in(value: object) -> int:
    """الدرجة التالية أعلى — عند القمة يثبت مع نفس القيمة."""
    percent = snap_to_level(value)
    if percent >= LEVELS[-1]:
        return LEVELS[-1]
    return LEVELS[LEVELS.index(percent) + 1]


def zoom_out(value: object) -> int:
    """الدرجة التالية أدنى — عند القاع يثبت."""
    percent = snap_to_level(value)
    if percent <= LEVELS[0]:
        return LEVELS[0]
    return LEVELS[LEVELS.index(percent) - 1]


def can_fit_text(width_px: int, font_px: int, text_length: int, zoom: object) -> "dict":
    """هل نص بطول معلوم يتسع في عرض مع تكبير معين — حساب صحيح بسيط."""
    if not isinstance(width_px, int) or isinstance(width_px, bool) or width_px <= 0:
        raise ZoomError(f"عرض غير منطقي: {width_px!r}")
    if not isinstance(font_px, int) or isinstance(font_px, bool) or font_px <= 0:
        raise ZoomError(f"حجم خط غير منطقي: {font_px!r}")
    if not isinstance(text_length, int) or isinstance(text_length, bool) or text_length < 0:
        raise ZoomError(f"طول نص غير منطقي: {text_length!r}")
    percent = snap_to_level(zoom)
    effective = int(font_px * percent / 100)
    needed = effective * max(1, text_length)
    return {"zoom": percent, "effective_font": effective,
            "fits": needed <= width_px, "needed_px": needed}
