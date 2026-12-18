"""luna_zinc_foods — أطعمة الزنك.

مصادر الزنك والمناعة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

ZN_MG_PER_100 = {
    "oysters": 39.0,
    "beef": 4.8,
    "pumpkin_seeds": 7.8,
    "chickpeas": 2.7,
    "cashews": 5.8,
    "yogurt": 2.0,
}

DAILY_TARGET = 11.0


def zinc_mg(food, grams):
        "ملليغرام زنك لكمية طعام."
        if food not in ZN_MG_PER_100:
                raise KeyError("unknown food")
        grams = float(grams)
        if grams < 0:
                raise ValueError("negative grams")
        return round(ZN_MG_PER_100[food] * grams / 100, 2)


def serving_target(food):
        "الجرامات اللازمة لبلوغ الهدف."
        if food not in ZN_MG_PER_100:
                raise KeyError("unknown food")
        per_100 = ZN_MG_PER_100[food]
        if per_100 <= 0:
                raise ValueError("zero value")
        return round(DAILY_TARGET / per_100 * 100, 1)


def immunity_meal(entries):
        "زنك وجبة [(طعام, جرام), ...]."
        return round(sum(zinc_mg(food, grams) for food, grams in entries), 2)


def source_type(food):
        "نوع المصدر: animal أو plant."
        if food not in ZN_MG_PER_100:
                raise KeyError("unknown food")
        animal = ("oysters", "beef", "yogurt")
        return "animal" if food in animal else "plant"


def variety_score(entries):
        "تنوع المصادر (حيواني + نباتي) 0-2."
        if not entries:
                return 0
        types = set(source_type(food) for food, _grams in entries)
        return len(types)


__all__ = [
    "ZN_MG_PER_100", "DAILY_TARGET", "zinc_mg",
    "serving_target", "immunity_meal", "source_type", "variety_score",
]
