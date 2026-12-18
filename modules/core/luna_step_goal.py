"""luna_step_goal — هدف الخطوات.

أهداف يومية وتقدم. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

BASE_GOAL = 8000


def goal_for(age, activity_level):
        "هدف الخطوات اليومي حسب العمر والنشاط."
        age = int(age)
        if age <= 0:
                raise ValueError("age must be positive")
        levels = {"sedentary": -2000, "moderate": 0, "active": 2000}
        if activity_level not in levels:
                raise ValueError("unknown activity level")
        goal = BASE_GOAL + levels[activity_level]
        if age >= 65:
                goal -= 1000
        return max(goal, 4000)


def progress_pct(steps, goal):
        "نسبة التقدم (0-100)."
        steps = float(steps)
        goal = float(goal)
        if goal <= 0:
                raise ValueError("goal must be positive")
        if steps < 0:
                raise ValueError("negative steps")
        return int(round(min(steps / goal * 100, 100.0)))


def days_met(daily_steps, goal):
        "عدد الأيام التي تحققت الهدف."
        goal = float(goal)
        if goal <= 0:
                raise ValueError("goal must be positive")
        return sum(1 for steps in daily_steps if float(steps) >= goal)


def remaining(steps, goal):
        "الخطوات المتبقية (صفر عند التحقق)."
        steps = float(steps)
        goal = float(goal)
        if goal <= 0:
                raise ValueError("goal must be positive")
        if steps < 0:
                raise ValueError("negative steps")
        return int(round(max(goal - steps, 0.0)))


def calories_estimate(steps, weight_kg):
        "تقدير سعرات المشي."
        steps = float(steps)
        weight_kg = float(weight_kg)
        if steps < 0 or weight_kg <= 0:
                raise ValueError("invalid values")
        return round(steps * weight_kg * 0.00045, 1)


__all__ = [
    "BASE_GOAL", "goal_for", "progress_pct",
    "days_met", "remaining", "calories_estimate",
]
