"""luna_rice_types — أنواع الأرز.

الأرز وقيمته وطهيه. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

RICES = {
    "white": {"calories": 130, "fiber": 0.4, "cook_min": 15},
    "brown": {"calories": 123, "fiber": 1.8, "cook_min": 35},
    "basmati": {"calories": 121, "fiber": 0.6, "cook_min": 12},
    "jasmine": {"calories": 129, "fiber": 0.4, "cook_min": 15},
}


def rice_info(rice):
        "معلومات الأرز."
        if rice not in RICES:
                raise KeyError("unknown rice")
        return dict(RICES[rice])


def cook_time(rice):
        "زمن الطهي."
        if rice not in RICES:
                raise KeyError("unknown rice")
        return RICES[rice]["cook_min"]


def fiber_comparison(rice_a, rice_b):
        "مقارنة ألياف."
        if rice_a not in RICES or rice_b not in RICES:
                raise KeyError("unknown rice")
        diff = RICES[rice_a]["fiber"] - RICES[rice_b]["fiber"]
        return round(diff, 2)


def bowl_calories(rice, bowls=1):
        "سعرات أكواب."
        bowls = int(bowls)
        if bowls < 0:
                raise ValueError("negative bowls")
        if rice not in RICES:
                raise KeyError("unknown rice")
        return bowls * RICES[rice]["calories"]


def whole_grain_options():
        "خيارات الحبة الكاملة."
        return ["brown"]


__all__ = [
    "RICES", "rice_info", "cook_time",
    "fiber_comparison", "bowl_calories", "whole_grain_options",
]
