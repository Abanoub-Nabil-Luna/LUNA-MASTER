"""luna_fiber_tracker — متتبع الألياف.

تتبع الألياف اليومية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

FIBER_PER_100G = {
    "oats": 10.0,
    "lentils": 8.0,
    "apple": 2.4,
    "broccoli": 2.6,
    "whole_bread": 6.0,
}


def fiber_grams(food, grams):
        "ألياف الكمية."
        if food not in FIBER_PER_100G:
                raise KeyError("unknown food")
        grams = float(grams)
        if grams < 0:
                raise ValueError("negative grams")
        return round(FIBER_PER_100G[food] * grams / 100.0, 1)


def daily_total(foods):
        "إجمالي اليوم."
        if not isinstance(foods, dict):
                raise ValueError("foods must be dict")
        total = 0.0
        for food, grams in foods.items():
                total += fiber_grams(food, grams)
        return round(total, 1)


def goal_check(total, target=30.0):
        "هل يحقق الهدف؟"
        total = float(total)
        target = float(target)
        if total < 0 or target <= 0:
                raise ValueError("bad input")
        if total >= target:
            return "met"
        if total >= target * 0.6:
            return "close"
        return "low"


def best_sources():
        "أفضل المصادر."
        return sorted(FIBER_PER_100G, key=lambda f: -FIBER_PER_100G[f])


def gap_to_goal(total, target=30.0):
        "النقص عن الهدف."
        total = float(total)
        target = float(target)
        if total < 0 or target <= 0:
                raise ValueError("bad input")
        return round(max(target - total, 0.0), 1)


__all__ = [
    "FIBER_PER_100G", "fiber_grams", "daily_total",
    "goal_check", "best_sources", "gap_to_goal",
]
