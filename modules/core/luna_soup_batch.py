"""luna_soup_batch — دفعة الشوربة.

حساب كميات الشوربة للأسبوع. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

LITERS_PER_SERVING = 0.4


def liters_for_servings(servings):
        "لترات الشوربة للوجبات."
        servings = int(servings)
        if servings <= 0:
                raise ValueError("servings must be positive")
        return round(servings * LITERS_PER_SERVING, 2)


def servings_from_liters(liters):
        "عدد الوجبات من لترات."
        liters = float(liters)
        if liters < 0:
                raise ValueError("negative liters")
        return int(liters / LITERS_PER_SERVING)


def fridge_days():
        "أيام حفظ الشوربة بالثلاجة."
        return 3


def portion_plan(liters, people):
        "خطة توزيع الوجبات."
        liters = float(liters)
        people = int(people)
        if liters < 0 or people <= 0:
                raise ValueError("bad input")
        total_servings = servings_from_liters(liters)
        return {
            "servings": total_servings,
            "per_person": total_servings // people,
            "remainder": total_servings % people,
        }


def freezer_split(liters, portion_liters=0.4):
        "تقسيم التجميد على أكواب."
        portion_liters = float(portion_liters)
        if liters < 0 or portion_liters <= 0:
                raise ValueError("bad input")
        cups = int(float(liters) / portion_liters)
        return {
            "cups": cups,
            "leftover_liters": round(float(liters) - cups * portion_liters, 2),
        }


__all__ = [
    "LITERS_PER_SERVING", "liters_for_servings", "servings_from_liters",
    "fridge_days", "portion_plan", "freezer_split",
]
