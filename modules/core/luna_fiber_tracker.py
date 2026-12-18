"""luna_fiber_tracker — متتبع الألياف.

ألياف الطعام والهدف اليومي. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

FIBER_G_PER_100 = {
    "lentils": 8.0,
    "oats": 10.0,
    "apple": 2.4,
    "broccoli": 2.6,
    "whole_bread": 6.0,
    "beans": 6.4,
}


def fiber_grams(food, grams):
        "جرامات الألياف لكمية طعام."
        if food not in FIBER_G_PER_100:
                raise KeyError("unknown food")
        grams = float(grams)
        if grams < 0:
                raise ValueError("negative grams")
        return round(FIBER_G_PER_100[food] * grams / 100, 2)


def daily_total(entries):
        "مجموع ألياف اليوم [(طعام, جرام), ...]."
        return round(sum(fiber_grams(food, grams) for food, grams in entries), 2)


def goal_progress(total_g, target_g=30.0):
        "نسبة التقدم نحو الهدف."
        total_g = float(total_g)
        target_g = float(target_g)
        if target_g <= 0:
                raise ValueError("target must be positive")
        if total_g < 0:
                raise ValueError("negative total")
        return int(round(min(total_g / target_g * 100, 100.0)))


def top_sources(entries):
        "أفضل مصدرين أليافًا [(طعام, جرام ألياف), ...]."
        scored = [(food, fiber_grams(food, grams)) for food, grams in entries]
        scored.sort(key=lambda pair: (-pair[1], pair[0]))
        return scored[:2]


def fiber_gap(total_g, target_g=30.0):
        "النقص عن الهدف (0 إن تحقق)."
        total_g = float(total_g)
        target_g = float(target_g)
        if target_g <= 0:
                raise ValueError("target must be positive")
        if total_g < 0:
                raise ValueError("negative total")
        return round(max(target_g - total_g, 0.0), 1)


__all__ = [
    "FIBER_G_PER_100", "fiber_grams", "daily_total",
    "goal_progress", "top_sources", "fiber_gap",
]
