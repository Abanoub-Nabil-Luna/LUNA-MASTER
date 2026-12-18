"""luna_coffee_brew — تحضير القهوة.

نسب التحميصة والوقت. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

BREW_TIME = {
    "espresso": 30,
    "pourover": 210,
    "french_press": 240,
    "aeropress": 90,
}

GRIND_SIZE = {
    "espresso": "fine",
    "pourover": "medium_fine",
    "french_press": "coarse",
    "aeropress": "fine_medium",
}


def coffee_grams(ratio_value, water_g):
        "جرامات البن من نسبة التخمير."
        ratio_value = float(ratio_value)
        water_g = float(water_g)
        if ratio_value <= 0 or water_g < 0:
                raise ValueError("invalid values")
        return round(water_g / ratio_value, 1)


def water_for(coffee_g, ratio_value):
        "الماء اللازم لجرام بن."
        coffee_g = float(coffee_g)
        ratio_value = float(ratio_value)
        if coffee_g < 0 or ratio_value <= 0:
                raise ValueError("invalid values")
        return round(coffee_g * ratio_value, 1)


def brew_time(method):
        "زمن التحضير بالثواني."
        if method not in BREW_TIME:
                raise KeyError("unknown method")
        return BREW_TIME[method]


def grind_size(method):
        "درجة الطحن."
        if method not in GRIND_SIZE:
                raise KeyError("unknown method")
        return GRIND_SIZE[method]


def cups_from_water(water_g, cup_g=250):
        "عدد الأكواب (كامل فقط)."
        water_g = float(water_g)
        cup_g = float(cup_g)
        if cup_g <= 0 or water_g < 0:
                raise ValueError("invalid values")
        return int(water_g // cup_g)


__all__ = [
    "BREW_TIME", "GRIND_SIZE", "coffee_grams",
    "water_for", "brew_time", "grind_size", "cups_from_water",
]
