"""luna_bmi_calc — حاسبة كتلة الجسم.

مؤشر كتلة الجسم وتصنيفه. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def bmi(weight_kg, height_m):
        "مؤشر كتلة الجسم."
        weight_kg = float(weight_kg)
        height_m = float(height_m)
        if weight_kg <= 0 or height_m <= 0:
                raise ValueError("bad inputs")
        return round(weight_kg / (height_m ** 2), 1)


def bmi_category(value):
        "تصنيف المؤشر."
        value = float(value)
        if value < 18.5:
                return "underweight"
        if value < 25:
                return "normal"
        if value < 30:
                return "overweight"
        return "obese"


def healthy_weight_range(height_m):
        "مدى الوزن الصحي بالمتر."
        height_m = float(height_m)
        if height_m <= 0:
                raise ValueError("bad height")
        low = round(18.5 * height_m ** 2, 1)
        high = round(24.9 * height_m ** 2, 1)
        return low, high


def bmi_from_imperial(pounds, inches):
        "المؤشر من وحدات إمبراطورية."
        pounds = float(pounds)
        inches = float(inches)
        if pounds <= 0 or inches <= 0:
                raise ValueError("bad inputs")
        weight_kg = pounds * 0.45359237
        height_m = inches * 0.0254
        return bmi(weight_kg, height_m)


def bmi_delta(value, target=22.0):
        "فرق المؤشر عن الهدف."
        value = float(value)
        target = float(target)
        return round(value - target, 1)


__all__ = [
    "bmi", "bmi_category", "healthy_weight_range",
    "bmi_from_imperial", "bmi_delta",
]
