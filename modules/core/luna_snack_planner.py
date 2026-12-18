"""luna_snack_planner — مخطط السناك.

تخطيط السناكات بين الوجبات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

SNACKS = {
    "apple": 95,
    "almonds": 165,
    "yogurt": 130,
    "carrots": 50,
    "boiled_egg": 78,
}


def snack_calories(snack):
        "سعرات السناك."
        if snack not in SNACKS:
                raise KeyError("unknown snack")
        return SNACKS[snack]


def within_budget(snack, budget):
        "هل السناك ضمن الميزانية السعرية؟"
        budget = int(budget)
        if budget < 0:
                raise ValueError("negative budget")
        return snack_calories(snack) <= budget


def options_under(budget):
        "الخيارات تحت الميزانية."
        budget = int(budget)
        if budget < 0:
                raise ValueError("negative budget")
        return sorted(s for s, c in SNACKS.items() if c <= budget)


def combo_calories(snacks):
        "سعرات مجموعة سناكات."
        if not isinstance(snacks, list):
                raise ValueError("snacks must be a list")
        total = 0
        for snack in snacks:
                total += snack_calories(snack)
        return total


def daily_snack_budget(daily_calories, meal_pct=0.8):
        "ميزانية السناك اليومية."
        daily_calories = float(daily_calories)
        meal_pct = float(meal_pct)
        if daily_calories <= 0 or not 0 <= meal_pct <= 1:
                raise ValueError("bad input")
        return round(daily_calories * (1 - meal_pct), 1)


__all__ = [
    "SNACKS", "snack_calories", "within_budget",
    "options_under", "combo_calories", "daily_snack_budget",
]
