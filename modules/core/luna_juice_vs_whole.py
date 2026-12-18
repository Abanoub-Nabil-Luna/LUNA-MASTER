"""luna_juice_vs_whole — العصير أم الثمرة.

مقارنة العصير بالثمرة الكاملة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

WHOLE_FRUIT_FIBER = {
    "orange": 3.1,
    "apple": 4.4,
    "grape": 0.9,
    "carrot": 2.8,
}

JUICE_FIBER_FACTOR = 0.2


def fiber_loss(fruit, grams):
        "فقدان الألياف بالعصر."
        if fruit not in WHOLE_FRUIT_FIBER:
                raise KeyError("unknown fruit")
        grams = float(grams)
        if grams < 0:
                raise ValueError("negative grams")
        whole = WHOLE_FRUIT_FIBER[fruit] * grams / 100.0
        juice = whole * JUICE_FIBER_FACTOR
        return round(whole - juice, 2)


def juice_fiber(fruit, grams):
        "ألياف العصير."
        if fruit not in WHOLE_FRUIT_FIBER:
                raise KeyError("unknown fruit")
        grams = float(grams)
        if grams < 0:
                raise ValueError("negative grams")
        whole = WHOLE_FRUIT_FIBER[fruit] * grams / 100.0
        return round(whole * JUICE_FIBER_FACTOR, 2)


def recommendation(fruit, grams, goal="fiber"):
        "توصية."
        if fruit not in WHOLE_FRUIT_FIBER:
                raise KeyError("unknown fruit")
        grams = float(grams)
        if grams < 0:
                raise ValueError("negative grams")
        if goal not in ("fiber", "convenience"):
                raise ValueError("unknown goal")
        if goal == "convenience":
            return "juice_ok"
        return "whole_better"


def sugar_speed_comparison():
        "سرعة امتصاص السكر."
        return {"whole": "slow", "juice": "fast"}


def fiber_report(fruits):
        "تقرير ألياف لسلة فواكه."
        if not isinstance(fruits, dict) or not fruits:
                raise ValueError("fruits must be non-empty dict")
        report = {}
        for fruit, grams in fruits.items():
                report[fruit] = {
                    "whole": round(WHOLE_FRUIT_FIBER[fruit] * float(grams) / 100.0, 2),
                    "juice": juice_fiber(fruit, grams),
                }
        return report


__all__ = [
    "WHOLE_FRUIT_FIBER", "JUICE_FIBER_FACTOR", "fiber_loss",
    "juice_fiber", "recommendation", "sugar_speed_comparison", "fiber_report",
]
