"""luna_pantry_staples — أساسيات المؤونة.

جرد المؤونة وقائمة الشراء. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

STAPLES = ("rice", "pasta", "lentils", "flour", "sugar", "oil", "salt", "canned_tomato")


def missing_staples(pantry):
        "النواقص من أساسيات المؤونة."
        if not isinstance(pantry, (list, tuple, set)):
                raise TypeError("pantry must be a list")
        return [item for item in STAPLES if item not in pantry]


def shopping_list(pantry, quantities=None):
        "قائمة شراء مع كميات افتراضية."
        if quantities is None:
            quantities = {item: 1 for item in STAPLES}
        missing = missing_staples(pantry)
        return {item: quantities.get(item, 1) for item in missing}


def pantry_score(pantry):
        "اكتمال المؤونة."
        if not isinstance(pantry, (list, tuple, set)):
                raise TypeError("pantry must be a list")
        have = sum(1 for item in STAPLES if item in pantry)
        return int(round(have / len(STAPLES) * 100))


def refill_plan(pantry, budget_items=2):
        "أول نواقص حسب الترتيب."
        budget_items = int(budget_items)
        if budget_items <= 0:
                raise ValueError("budget must be positive")
        return missing_staples(pantry)[:budget_items]


def runs_out_in(pantry_counts, daily_use):
        "أيام النفاد لأول صنف."
        if not pantry_counts:
                return None
        daily_use = float(daily_use)
        if daily_use <= 0:
                raise ValueError("daily use must be positive")
        days = [max(int(count), 0) / daily_use for count in pantry_counts.values()]
        return round(min(days), 1)


__all__ = [
    "STAPLES", "missing_staples", "shopping_list",
    "pantry_score", "refill_plan", "runs_out_in",
]
