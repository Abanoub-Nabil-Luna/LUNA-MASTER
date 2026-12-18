"""luna_sugar_substitutes — بدائل السكر.

مقارنة المحليات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

SWEETNESS_FACTOR = {
    "stevia": 200.0,
    "erythritol": 0.7,
    "xylitol": 1.0,
    "honey": 1.1,
    "maple": 1.0,
}

CALORIES_PER_TSP = {
    "sugar": 16.0,
    "stevia": 0.0,
    "erythritol": 0.2,
    "xylitol": 9.6,
    "honey": 21.0,
    "maple": 17.0,
}


def sweetness_ratio(substitute):
        "قوة التحلية مقابل السكر."
        if substitute not in SWEETNESS_FACTOR:
                raise KeyError("unknown substitute")
        return SWEETNESS_FACTOR[substitute]


def equivalent_amount(sugar_tsp, substitute):
        "كمية البديل المكافئة."
        if substitute not in SWEETNESS_FACTOR:
                raise KeyError("unknown substitute")
        sugar_tsp = float(sugar_tsp)
        if sugar_tsp < 0:
                raise ValueError("negative amount")
        factor = SWEETNESS_FACTOR[substitute]
        if factor == 0:
                raise ValueError("zero sweetness")
        return round(sugar_tsp / factor, 2)


def calories_saved(sugar_tsp, substitute):
        "السعرات الموفرة بالاستبدال."
        if substitute not in CALORIES_PER_TSP:
                raise KeyError("unknown substitute")
        sugar_tsp = float(sugar_tsp)
        if sugar_tsp < 0:
                raise ValueError("negative amount")
        saved = sugar_tsp * (CALORIES_PER_TSP["sugar"] - CALORIES_PER_TSP[substitute])
        return round(saved, 1)


def zero_calorie_options():
        "المحليات شبه صفرية السعرات."
        return sorted(name for name, calories in CALORIES_PER_TSP.items() if calories <= 1.0)


def swap_advice(daily_sugar_tsp):
        "نصيحة استبدال يومية."
        daily_sugar_tsp = float(daily_sugar_tsp)
        if daily_sugar_tsp < 0:
                raise ValueError("negative amount")
        if daily_sugar_tsp <= 6:
            return "ok_keep"
        if daily_sugar_tsp <= 12:
            return "half_swap"
        return "full_swap"


__all__ = [
    "SWEETNESS_FACTOR", "CALORIES_PER_TSP", "sweetness_ratio",
    "equivalent_amount", "calories_saved", "zero_calorie_options", "swap_advice",
]
