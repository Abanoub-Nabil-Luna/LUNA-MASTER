"""luna_calcium_foods — أطعمة الكالسيوم.

كالسيوم الطعام وصحة العظام. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

CA_MG_PER_100 = {
    "milk": 125.0,
    "yogurt": 110.0,
    "cheese": 721.0,
    "tofu_calcium_set": 350.0,
    "almonds": 269.0,
    "kale": 150.0,
}

DAILY_TARGET = 1000.0


def calcium_mg(food, grams):
        "ملليغرام كالسيوم لكمية طعام."
        if food not in CA_MG_PER_100:
                raise KeyError("unknown food")
        grams = float(grams)
        if grams < 0:
                raise ValueError("negative grams")
        return round(CA_MG_PER_100[food] * grams / 100, 1)


def dairy_free_sources():
        "مصادر خالية من الألبان."
        dairy = ("milk", "yogurt", "cheese")
        return sorted(food for food in CA_MG_PER_100 if food not in dairy)


def bone_day_plan(entries):
        "كالسيوم يوم [(طعام, جرام), ...]."
        return round(sum(calcium_mg(food, grams) for food, grams in entries), 1)


def coverage(entries):
        "تغطية الهدف اليومي."
        total = bone_day_plan(entries)
        return int(round(min(total / DAILY_TARGET * 100, 100.0)))


def glass_milk_equivalent(total_mg):
        "كم كوب حليب (240 جم) تكافئ الكمية."
        total_mg = float(total_mg)
        if total_mg < 0:
                raise ValueError("negative value")
        per_glass = calcium_mg("milk", 240)
        return round(total_mg / per_glass, 2)


__all__ = [
    "CA_MG_PER_100", "DAILY_TARGET", "calcium_mg",
    "dairy_free_sources", "bone_day_plan", "coverage", "glass_milk_equivalent",
]
