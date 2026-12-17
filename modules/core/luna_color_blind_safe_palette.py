# -*- coding: utf-8 -*-
"""لوحة آمنة لعمى الألوان (S-ADJ) — Okabe-Ito تخصيص حتمي.

الرسوم تحتاج ألوانًا يميزها الجميع؛ هذه اللوحة تعتمد ألوان
Okabe-Ito الثمانية المضادة لعمى الألوان، تخصصها للفئات
بترتيب معلن، وتتحقق من اختلاف زوجين — حتمية بلا I/O.

العقد:
- الألوان: 8 ثوابت معلنة بأسمائها — لا توليد ولا عشوائية.
- التخصيص: فئة n تأخذ اللون رقم n mod 8 (دورة معلنة).
- التحقق: لونان متطابقان لنفس الدور ⇒ رفض صريح.
- اختيار زوج متباين: دلالة مختلفة فقط (لا حساب لون هنا).
"""
from __future__ import annotations

__all__ = ["ColorBlindSafePalette", "PaletteAssignError", "OKABE_ITO", "MAX_COLORS"]


MAX_COLORS = len(OKABE_ITO) if False else 8

OKABE_ITO = {
    "black": "#000000",
    "orange": "#E69F00",
    "sky_blue": "#56B4E9",
    "bluish_green": "#009E73",
    "yellow": "#F0E442",
    "blue": "#0072B2",
    "vermillion": "#D55E00",
    "reddish_purple": "#CC79A7",
}

OKABE_ORDER = ("black", "orange", "sky_blue", "bluish_green",
               "yellow", "blue", "vermillion", "reddish_purple")


class PaletteAssignError(ValueError):
    """تخصيص لون تالف — رسائل عربية."""


class ColorBlindSafePalette:
    """لوحة Okabe-Ito: تخصيص دوري حتمي."""

    def __init__(self, start_index: object = 0) -> None:
        if not isinstance(start_index, int) or isinstance(start_index, bool) \
                or not (0 <= start_index < MAX_COLORS):
            raise PaletteAssignError(f"بداية الدورة بين 0 و{MAX_COLORS - 1}: {start_index!r}")
        self._start = start_index

    def assign(self, category_index: object) -> "dict":
        """يخصص لونًا لفئة رقمية — دورة mod 8."""
        if not isinstance(category_index, int) or isinstance(category_index, bool) \
                or category_index < 0:
            raise PaletteAssignError(f"رقم الفئة عدد غير سالب: {category_index!r}")
        position = (self._start + category_index) % MAX_COLORS
        name = OKABE_ORDER[position]
        return {"category": category_index, "name": name, "hex": OKABE_ITO[name]}

    def assign_many(self, count: object) -> "list":
        """يخصص ألوانًا لفئات 0..count-1 — التالف يرفض."""
        if not isinstance(count, int) or isinstance(count, bool) or count < 1:
            raise PaletteAssignError(f"عدد الفئات ≥1: {count!r}")
        if count > 64:
            raise PaletteAssignError(f"حد 64 فئة: {count}")
        return [self.assign(index) for index in range(count)]

    def pair_distinct(self, index_a: object, index_b: object) -> "bool":
        """هل لونا فئتين مختلفان فعلًا (أسماء مختلفة)؟"""
        return self.assign(index_a)["name"] != self.assign(index_b)["name"]

    def all_colors(self) -> "list":
        """الألوان الثمانية بترتيبها المعلن."""
        return [{"name": name, "hex": OKABE_ITO[name]} for name in OKABE_ORDER]
