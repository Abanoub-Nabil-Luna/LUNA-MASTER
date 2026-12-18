"""luna_vitamin_c_foods — أطعمة فيتامين C.

مصادر فيتامين C وحاجته. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

VITC_MG_PER_100 = {
    "orange": 53.0,
    "kiwi": 92.0,
    "bell_pepper": 128.0,
    "strawberry": 59.0,
    "broccoli": 89.0,
    "lemon": 53.0,
}

DAILY_TARGET = 75.0


def vitc_mg(food, grams):
        "ملليغرام فيتامين C لكمية طعام."
        if food not in VITC_MG_PER_100:
                raise KeyError("unknown food")
        grams = float(grams)
        if grams < 0:
                raise ValueError("negative grams")
        return round(VITC_MG_PER_100[food] * grams / 100, 1)


def target_met(vitc_total):
        "هل تحقق الهدف اليومي؟"
        vitc_total = float(vitc_total)
        if vitc_total < 0:
                raise ValueError("negative value")
        return vitc_total >= DAILY_TARGET


def best_source():
        "أغنى مصدر في الفهرس."
        return max(VITC_MG_PER_100, key=lambda food: VITC_MG_PER_100[food])


def serving_for_target(food):
        "الجرامات اللازمة لبلوغ الهدف اليومي."
        if food not in VITC_MG_PER_100:
                raise KeyError("unknown food")
        return round(DAILY_TARGET / VITC_MG_PER_100[food] * 100, 1)


def day_plan(foods_grams):
        "خطة يوم [(طعام, جرام), ...] ومجموعها."
        total = 0.0
        for food, grams in foods_grams:
                total += vitc_mg(food, grams)
        return round(total, 1)


__all__ = [
    "VITC_MG_PER_100", "DAILY_TARGET", "vitc_mg",
    "target_met", "best_source", "serving_for_target", "day_plan",
]
