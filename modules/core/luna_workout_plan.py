"""luna_workout_plan — خطة تمرين.

بناء خطة تمرين أسبوعية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def weekly_plan(exercises, days):
        "يوزع التمارين على الأيام بالتناوب."
        exercises = list(exercises)
        days = int(days)
        if days <= 0:
                raise ValueError("days must be positive")
        if not exercises:
                return []
        return [exercises[i % len(exercises)] for i in range(days)]


def volume_estimate(sets, reps, weight_kg):
        "الحجم التدريبي المقدر."
        sets = int(sets)
        reps = int(reps)
        weight_kg = float(weight_kg)
        if sets <= 0 or reps <= 0 or weight_kg < 0:
                raise ValueError("bad inputs")
        return round(sets * reps * weight_kg, 1)


def one_rep_max_estimate(weight_kg, reps):
        "تقدير أقصى تكرار (إبلي)."
        weight_kg = float(weight_kg)
        reps = int(reps)
        if weight_kg <= 0 or reps <= 0:
                raise ValueError("bad inputs")
        return round(weight_kg * (1 + reps / 30), 1)


def progressive_overload(weight_kg, weeks, increment=2.5):
        "خطة زيادة تدريجية."
        weeks = int(weeks)
        increment = float(increment)
        if weeks <= 0 or increment < 0:
                raise ValueError("bad inputs")
        return [round(weight_kg + increment * w, 2) for w in range(weeks)]


def rest_day_balance(days, rest_days):
        "يتحقق من توازن أيام الراحة."
        days = int(days)
        rest_days = int(rest_days)
        if days <= 0:
                raise ValueError("bad days")
        if not 0 <= rest_days <= days:
                raise ValueError("bad rest days")
        return round(rest_days * 100 / days, 1)


__all__ = [
    "weekly_plan", "volume_estimate", "one_rep_max_estimate",
    "progressive_overload", "rest_day_balance",
]
