"""luna_calorie_balance — ميزان السعرات.

دخل وحرق وفرق. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def calorie_balance(intake, burned):
        "الفرق بين الدخل والحرق."
        intake = int(intake)
        burned = int(burned)
        if intake < 0 or burned < 0:
                raise ValueError("negative values")
        return intake - burned


def balance_label(balance, tolerance=100):
        "تصنيف الميزان."
        balance = int(balance)
        tolerance = int(tolerance)
        if tolerance < 0:
                raise ValueError("negative tolerance")
        if balance > tolerance:
                return "surplus"
        if balance < -tolerance:
                return "deficit"
        return "balanced"


def weekly_balance(daily_balances):
        "مجموع ميزان أسبوع."
        return sum(daily_balances)


def weight_change_estimate(balance, calories_per_kg=7700):
        "تقدير تغير الوزن بالكيلوجرام."
        balance = float(balance)
        calories_per_kg = float(calories_per_kg)
        if calories_per_kg <= 0:
                raise ValueError("bad calories_per_kg")
        return round(balance / calories_per_kg, 3)


def bmr_mifflin(weight_kg, height_cm, age, male=True):
        "معدل الأيض الأساسي (ميفلين-سانت جيور)."
        weight_kg = float(weight_kg)
        height_cm = float(height_cm)
        age = int(age)
        if weight_kg <= 0 or height_cm <= 0 or age <= 0:
                raise ValueError("bad inputs")
        base = 10 * weight_kg + 6.25 * height_cm - 5 * age
        return round(base + (5 if male else -161), 1)


__all__ = [
    "calorie_balance", "balance_label", "weekly_balance",
    "weight_change_estimate", "bmr_mifflin",
]
