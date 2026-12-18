"""luna_meal_prep_plan — خطة تحضير الوجبات.

تحضير الوجبات مسبقًا للأسبوع. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def containers_needed(servings, per_container):
        "عدد العلب."
        servings = int(servings)
        per_container = int(per_container)
        if servings <= 0 or per_container <= 0:
                raise ValueError("bad input")
        import math
        return int(math.ceil(servings / per_container))


def prep_minutes(recipes_minutes):
        "زمن التحضير الكلي."
        if not isinstance(recipes_minutes, list) or not recipes_minutes:
                raise ValueError("recipes_minutes must be non-empty list")
        return sum(int(m) for m in recipes_minutes)


def batch_cooking(copies, base_minutes):
        "زمن الطهي المتعدد."
        copies = int(copies)
        base_minutes = int(base_minutes)
        if copies <= 0 or base_minutes <= 0:
                raise ValueError("bad input")
        return round(base_minutes * (1 + (copies - 1) * 0.2), 1)


def fridge_life_days(prepped):
        "أيام الحفظ."
        prepped = int(prepped)
        if prepped <= 0:
                raise ValueError("prepped must be positive")
        if prepped <= 10:
            return 4
        if prepped <= 25:
            return 3
        return 2


def prep_day_plan(recipes_minutes, session_minutes):
        "الوصفات التي تتسع في جلسة."
        if not isinstance(recipes_minutes, list):
                raise ValueError("recipes_minutes must be a list")
        session_minutes = int(session_minutes)
        if session_minutes < 0:
                raise ValueError("negative session")
        remaining = session_minutes
        planned = []
        for minutes in recipes_minutes:
                minutes = int(minutes)
                if minutes <= remaining:
                        planned.append(minutes)
                        remaining -= minutes
        return planned


__all__ = [
    "containers_needed", "prep_minutes", "batch_cooking",
    "fridge_life_days", "prep_day_plan",
]
