"""luna_soup_bases — قواعد الشوربة.

أساسات الشوربة وسماكتها. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

BASES = {
    "broth": 10,
    "cream": 200,
    "tomato": 40,
    "lentil": 90,
}

THICKENERS = {
    "flour": 0.5,
    "cornstarch": 0.4,
    "potato_mash": 0.7,
}


def base_calories(base, portions=1):
        "سعرات الأساس لعدد حصص."
        if base not in BASES:
                raise KeyError("unknown base")
        portions = int(portions)
        if portions <= 0:
                raise ValueError("portions must be positive")
        return BASES[base] * portions


def thicken(milliliters, thickener, grams):
        "سماكة بعد إضافة مكثف (نسبة تقريبية)."
        if thickener not in THICKENERS:
                raise KeyError("unknown thickener")
        milliliters = float(milliliters)
        grams = float(grams)
        if milliliters <= 0 or grams < 0:
                raise ValueError("invalid values")
        increase = grams * THICKENERS[thickener]
        return round(milliliters + increase, 1)


def soup_verdict(calories_per_bowl):
        "تصنيف الشوربة."
        calories_per_bowl = float(calories_per_bowl)
        if calories_per_bowl < 0:
                raise ValueError("negative calories")
        if calories_per_bowl < 120:
            return "light"
        if calories_per_bowl <= 300:
            return "moderate"
        return "rich"


def batch_liters(bowls, liters_per_bowl=0.4):
        "لترات الدفعة."
        bowls = int(bowls)
        liters_per_bowl = float(liters_per_bowl)
        if bowls < 0 or liters_per_bowl <= 0:
                raise ValueError("invalid values")
        return round(bowls * liters_per_bowl, 2)


def salt_check(salt_teaspoons, liters):
        "فحص الملوحة (ملعقة/لتر)."
        salt_teaspoons = float(salt_teaspoons)
        liters = float(liters)
        if salt_teaspoons < 0 or liters <= 0:
                raise ValueError("invalid values")
        ratio_value = salt_teaspoons / liters
        if ratio_value > 1:
            return "too_salty"
        if ratio_value < 0.5:
            return "bland"
        return "ok"


__all__ = [
    "BASES", "THICKENERS", "base_calories",
    "thicken", "soup_verdict", "batch_liters", "salt_check",
]
