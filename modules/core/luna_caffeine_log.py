"""luna_caffeine_log — سجل الكافيين.

تتبع الكافيين اليومي. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

CAFFEINE_MG = {
    "coffee": 95,
    "espresso": 65,
    "tea": 47,
    "energy_drink": 80,
    "cola": 34,
}

SAFE_DAILY = 400.0


def drink_mg(drink, cups=1):
        "ملليغرام كافيين لمشروب."
        if drink not in CAFFEINE_MG:
                raise KeyError("unknown drink")
        cups = int(cups)
        if cups < 0:
                raise ValueError("negative cups")
        return CAFFEINE_MG[drink] * cups


def day_total(log):
        "مجموع اليوم [(مشروب, أكواب), ...]."
        return sum(drink_mg(drink, cups) for drink, cups in log)


def safe_check(total_mg):
        "هل المجموع ضمن الحد الآمن؟"
        total_mg = float(total_mg)
        if total_mg < 0:
                raise ValueError("negative total")
        return total_mg <= SAFE_DAILY


def remaining_allowance(total_mg):
        "المتبقي الآمن (0 عند التجاوز)."
        total_mg = float(total_mg)
        if total_mg < 0:
                raise ValueError("negative total")
        return round(max(SAFE_DAILY - total_mg, 0.0), 1)


def strongest(log):
        "أعلى مشروب كافيينًا في السجل أو None."
        if not log:
                return None
        best = None
        best_mg = -1
        for drink, _cups in log:
                if drink_mg(drink) > best_mg:
                        best_mg = drink_mg(drink)
                        best = drink
        return best


__all__ = [
    "CAFFEINE_MG", "SAFE_DAILY", "drink_mg",
    "day_total", "safe_check", "remaining_allowance", "strongest",
]
