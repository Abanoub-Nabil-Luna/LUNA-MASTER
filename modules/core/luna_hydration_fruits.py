"""luna_hydration_fruits — فواكه الترطيب.

محتوى الماء في الفواكه. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

WATER_PCT = {
    "watermelon": 92,
    "cucumber": 96,
    "orange": 87,
    "grapes": 81,
    "banana": 74,
    "strawberry": 91,
}


def water_grams(food, grams):
        "جرامات الماء في كمية فاكهة."
        if food not in WATER_PCT:
                raise KeyError("unknown fruit")
        grams = float(grams)
        if grams < 0:
                raise ValueError("negative grams")
        return round(grams * WATER_PCT[food] / 100, 1)


def hydration_rank():
        "ترتيب الفواكه ترطيبًا تنازليًا."
        return sorted(WATER_PCT.items(), key=lambda pair: (-pair[1], pair[0]))


def snack_hydration(items_grams):
        "ماء مجموعة سناك [(فاكهة, جرام), ...]."
        return round(sum(water_grams(food, grams) for food, grams in items_grams), 1)


def hydrating_enough(food, grams):
        "هل الكمية ترطيب جيد (أكثر من 100 جم ماء)؟"
        return water_grams(food, grams) > 100


def dry_vs_juicy(food):
        "تصنيف: juicy إذا 85% ماء أو أكثر."
        if food not in WATER_PCT:
                raise KeyError("unknown fruit")
        return "juicy" if WATER_PCT[food] >= 85 else "dry"


__all__ = [
    "WATER_PCT", "water_grams", "hydration_rank",
    "snack_hydration", "hydrating_enough", "dry_vs_juicy",
]
