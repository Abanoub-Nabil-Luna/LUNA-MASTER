"""luna_hydration_foods — أطعمة الترطيب.

الأطعمة الغنية بالماء. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

WATER_PCT = {
    "cucumber": 96.0,
    "watermelon": 92.0,
    "tomato": 94.0,
    "orange": 87.0,
    "yogurt": 85.0,
    "strawberry": 91.0,
}


def water_grams(food, grams):
        "محتوى الماء بالغرام."
        if food not in WATER_PCT:
                raise KeyError("unknown food")
        grams = float(grams)
        if grams < 0:
                raise ValueError("negative grams")
        return round(grams * WATER_PCT[food] / 100.0, 1)


def hydration_score(foods):
        "درجة ترطيب من الطعام."
        if not isinstance(foods, dict) or not foods:
                raise ValueError("foods must be non-empty dict")
        water = 0.0
        mass = 0.0
        for food, grams in foods.items():
                if food not in WATER_PCT:
                        raise KeyError("unknown food")
                water += water_grams(food, grams)
                mass += float(grams)
        return round(water / mass * 100.0, 1)


def ml_equivalent(foods):
        "مكافئ المليلتر."
        if not isinstance(foods, dict) or not foods:
                raise ValueError("foods must be non-empty dict")
        water = 0.0
        for food, grams in foods.items():
                water += water_grams(food, grams)
        return round(water, 1)


def most_hydrating(n=3):
        "أعلى الأطعمة ماءً."
        n = int(n)
        if n <= 0:
                raise ValueError("n must be positive")
        ranked = sorted(WATER_PCT.items(), key=lambda pair: (-pair[1], pair[0]))
        return [food for food, _ in ranked[:n]]


def summer_plate():
        "طبق صيفي مرطب."
        return ["cucumber", "watermelon", "tomato"]


__all__ = [
    "WATER_PCT", "water_grams", "hydration_score",
    "ml_equivalent", "most_hydrating", "summer_plate",
]
