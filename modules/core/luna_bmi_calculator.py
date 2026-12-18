"""luna_bmi_calculator — حاسبة كتلة الجسم.

حساب مؤشر كتلة الجسم وتصنيفه. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def bmi(weight_kg, height_m):
        "حساب المؤشر."
        weight_kg = float(weight_kg)
        height_m = float(height_m)
        if weight_kg <= 0 or height_m <= 0:
                raise ValueError("weight and height must be positive")
        return round(weight_kg / (height_m ** 2), 1)


def classify(bmi_value):
        "تصنيف المؤشر."
        bmi_value = float(bmi_value)
        if bmi_value <= 0:
                raise ValueError("bmi must be positive")
        if bmi_value < 18.5:
            return "underweight"
        if bmi_value < 25:
            return "normal"
        if bmi_value < 30:
            return "overweight"
        return "obese"


def healthy_weight_range(height_m):
        "نطاق الوزن الصحي."
        height_m = float(height_m)
        if height_m <= 0:
                raise ValueError("height must be positive")
        low = round(18.5 * height_m ** 2, 1)
        high = round(24.9 * height_m ** 2, 1)
        return (low, high)


def weight_to_lose(weight_kg, height_m):
        "الوزن الزائد عن النطاق الصحي."
        weight_kg = float(weight_kg)
        _, high = healthy_weight_range(height_m)
        return round(max(weight_kg - high, 0.0), 1)


def bmi_trend(values):
        "اتجاه المؤشر."
        if not isinstance(values, list) or len(values) < 2:
                raise ValueError("need at least two values")
        first, last = values[0], values[-1]
        if last > first:
                return "up"
        if last < first:
                return "down"
        return "flat"


__all__ = [
    "bmi", "classify", "healthy_weight_range",
    "weight_to_lose", "bmi_trend",
]
