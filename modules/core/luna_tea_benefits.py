"""luna_tea_benefits — فوائد الشاي.

أنواع الشاي وخواصه. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

TEAS = {
    "green": {"caffeine": 30, "steep_min": 3, "temp_c": 80},
    "black": {"caffeine": 47, "steep_min": 4, "temp_c": 100},
    "white": {"caffeine": 15, "steep_min": 5, "temp_c": 75},
    "herbal": {"caffeine": 0, "steep_min": 7, "temp_c": 100},
}


def tea_info(tea):
        "معلومات الشاي."
        if tea not in TEAS:
                raise KeyError("unknown tea")
        return dict(TEAS[tea])


def caffeine_check(tea, daily_cups, limit=400):
        "فحص الكافيين."
        if tea not in TEAS:
                raise KeyError("unknown tea")
        daily_cups = int(daily_cups)
        limit = float(limit)
        if daily_cups < 0 or limit <= 0:
                raise ValueError("bad input")
        total = TEAS[tea]["caffeine"] * daily_cups
        return {"mg": total, "ok": total <= limit}


def brew_temp_ok(current_c, tea):
        "هل حرارة التخمير مناسبة؟"
        if tea not in TEAS:
                raise KeyError("unknown tea")
        current_c = float(current_c)
        ideal = TEAS[tea]["temp_c"]
        return abs(current_c - ideal) <= 5.0


def decaf_options():
        "الخيارات خالية الكافيين."
        return sorted(t for t, info in TEAS.items() if info["caffeine"] == 0)


def evening_teas():
        "شاي المساء."
        return decaf_options()


__all__ = [
    "TEAS", "tea_info", "caffeine_check",
    "brew_temp_ok", "decaf_options", "evening_teas",
]
