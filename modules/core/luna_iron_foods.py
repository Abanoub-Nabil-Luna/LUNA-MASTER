"""luna_iron_foods — أطعمة الحديد.

حديد الطعام وامتصاصه. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

IRON_MG_PER_100 = {
    "red_meat": 2.6,
    "lentils": 6.5,
    "spinach": 2.7,
    "tofu": 5.4,
    "pumpkin_seeds": 8.8,
    "chickpeas": 4.3,
}

BOOST_WITH_VITC = 1.3


def iron_mg(food, grams):
        "ملليغرام الحديد لكمية طعام."
        if food not in IRON_MG_PER_100:
                raise KeyError("unknown food")
        grams = float(grams)
        if grams < 0:
                raise ValueError("negative grams")
        return round(IRON_MG_PER_100[food] * grams / 100, 2)


def meal_iron(entries):
        "حديد الوجبة [(طعام, جرام), ...]."
        return round(sum(iron_mg(food, grams) for food, grams in entries), 2)


def plant_absorption(iron_mg_value, with_vitc=False):
        "الحديد الممتص مع/بدون فيتامين C."
        iron_mg_value = float(iron_mg_value)
        if iron_mg_value < 0:
                raise ValueError("negative mg")
        factor = BOOST_WITH_VITC if with_vitc else 1.0
        return round(iron_mg_value * 0.18 * factor, 3)


def daily_progress(meal_iron_value, target=8.0):
        "تقدم نحو هدف الحديد اليومي."
        meal_iron_value = float(meal_iron_value)
        target = float(target)
        if target <= 0:
                raise ValueError("target must be positive")
        if meal_iron_value < 0:
                raise ValueError("negative value")
        return int(round(min(meal_iron_value / target * 100, 100.0)))


def richest_source():
        "أغنى مصدر في الفهرس."
        return max(IRON_MG_PER_100, key=lambda food: IRON_MG_PER_100[food])


__all__ = [
    "IRON_MG_PER_100", "BOOST_WITH_VITC", "iron_mg",
    "meal_iron", "plant_absorption", "daily_progress", "richest_source",
]
