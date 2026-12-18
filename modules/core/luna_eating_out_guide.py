"""luna_eating_out_guide — دليل الأكل خارجيًا.

اختيارات ذكية في المطاعم. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

COOKING_METHODS = {
    "grilled": {"calories_factor": 1.0, "verdict": "best"},
    "baked": {"calories_factor": 1.1, "verdict": "good"},
    "fried": {"calories_factor": 1.6, "verdict": "limit"},
    "deep_fried": {"calories_factor": 1.9, "verdict": "avoid"},
}


def method_verdict(method):
        "حكم طريقة الطبخ."
        if method not in COOKING_METHODS:
                raise KeyError("unknown method")
        return COOKING_METHODS[method]["verdict"]


def adjusted_calories(base_calories, method):
        "سعرات معدلة بالطريقة."
        if method not in COOKING_METHODS:
                raise KeyError("unknown method")
        base_calories = float(base_calories)
        if base_calories < 0:
                raise ValueError("negative calories")
        return round(base_calories * COOKING_METHODS[method]["calories_factor"], 1)


def menu_ranking(methods):
        "ترتيب قائمة الطعام."
        if not isinstance(methods, list) or not methods:
                raise ValueError("methods must be non-empty list")
        order = {"best": 0, "good": 1, "limit": 2, "avoid": 3}
        ranked = sorted(set(methods), key=lambda m: (order[method_verdict(m)], m))
        return ranked


def meal_swap(base_calories, method, target_method):
        "التوفير من التبديل."
        adjusted = adjusted_calories(base_calories, method)
        target = adjusted_calories(base_calories, target_method)
        return round(adjusted - target, 1)


def weekly_eating_out(occasions, avg_calories, daily_target):
        "أثر الأكل الخارجي."
        occasions = int(occasions)
        avg_calories = float(avg_calories)
        daily_target = float(daily_target)
        if occasions < 0 or avg_calories < 0 or daily_target <= 0:
                raise ValueError("bad input")
        total = occasions * avg_calories
        return {
            "total": round(total, 1),
            "vs_target_pct": round(total / (daily_target * 7) * 100.0, 1),
        }


__all__ = [
    "COOKING_METHODS", "method_verdict", "adjusted_calories",
    "menu_ranking", "meal_swap", "weekly_eating_out",
]
