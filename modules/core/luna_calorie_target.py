"""luna_calorie_target — هدف السعرات.

حساب السعرات اليومية المستهدفة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

ACTIVITY_FACTORS = {
    "sedentary": 1.2,
    "light": 1.375,
    "moderate": 1.55,
    "active": 1.725,
}


def bmr_male(weight_kg, height_cm, age):
        "معدل الأيض الأساسي للذكر."
        weight_kg = float(weight_kg)
        height_cm = float(height_cm)
        age = float(age)
        if weight_kg <= 0 or height_cm <= 0 or age <= 0:
                raise ValueError("all values must be positive")
        return round(10 * weight_kg + 6.25 * height_cm - 5 * age + 5, 1)


def bmr_female(weight_kg, height_cm, age):
        "معدل الأيض الأساسي للأنثى."
        weight_kg = float(weight_kg)
        height_cm = float(height_cm)
        age = float(age)
        if weight_kg <= 0 or height_cm <= 0 or age <= 0:
                raise ValueError("all values must be positive")
        return round(10 * weight_kg + 6.25 * height_cm - 5 * age - 161, 1)


def tdee(bmr_value, activity):
        "إجمالي السعرات اليومية."
        if activity not in ACTIVITY_FACTORS:
                raise KeyError("unknown activity")
        return round(bmr_value * ACTIVITY_FACTORS[activity], 1)


def goal_calories(tdee_value, goal):
        "سعرات الهدف."
        if goal not in ("lose", "maintain", "gain"):
                raise ValueError("unknown goal")
        if goal == "lose":
                return round(tdee_value - 500, 1)
        if goal == "gain":
                return round(tdee_value + 300, 1)
        return round(tdee_value, 1)


def plan_summary(weight_kg, height_cm, age, sex, activity, goal):
        "ملخص خطة السعرات."
        if sex == "male":
            base = bmr_male(weight_kg, height_cm, age)
        elif sex == "female":
            base = bmr_female(weight_kg, height_cm, age)
        else:
            raise ValueError("unknown sex")
        total = tdee(base, activity)
        return {
            "bmr": base,
            "tdee": total,
            "target": goal_calories(total, goal),
        }


__all__ = [
    "ACTIVITY_FACTORS", "bmr_male", "bmr_female",
    "tdee", "goal_calories", "plan_summary",
]
