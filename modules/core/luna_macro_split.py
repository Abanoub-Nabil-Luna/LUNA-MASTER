"""luna_macro_split — تقسيم المغذيات.

توزيع البروتين والكارب والدهون. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

CALORIES_PER_GRAM = {"protein": 4, "carbs": 4, "fat": 9}
DEFAULT_RATIOS = {"protein": 0.30, "carbs": 0.45, "fat": 0.25}


def validate_ratios(ratios):
        "التحقق من صحة النسب."
        if not isinstance(ratios, dict):
                raise ValueError("ratios must be dict")
        for key in ("protein", "carbs", "fat"):
                if key not in ratios:
                        raise ValueError("missing: " + key)
        total = sum(float(v) for v in ratios.values())
        return abs(total - 1.0) < 0.01


def macro_grams(calories, ratios=None):
        "غرامات المغذيات."
        ratios = ratios or DEFAULT_RATIOS
        if not validate_ratios(ratios):
                raise ValueError("ratios must sum to 1")
        calories = float(calories)
        if calories < 0:
                raise ValueError("negative calories")
        grams = {}
        for macro, ratio in ratios.items():
                grams[macro] = round(calories * ratio / CALORIES_PER_GRAM[macro], 1)
        return grams


def protein_target(weight_kg, factor=1.6):
        "هدف البروتين اليومي."
        weight_kg = float(weight_kg)
        factor = float(factor)
        if weight_kg <= 0 or factor <= 0:
                raise ValueError("bad input")
        return round(weight_kg * factor, 1)


def meal_split(calories, meals):
        "توزيع السعرات على الوجبات."
        calories = float(calories)
        meals = int(meals)
        if calories < 0 or meals <= 0:
                raise ValueError("bad input")
        return round(calories / meals, 1)


def macro_summary(calories, weight_kg):
        "ملخص المغذيات."
        grams = macro_grams(calories)
        grams["protein_target"] = protein_target(weight_kg)
        return grams


__all__ = [
    "CALORIES_PER_GRAM", "DEFAULT_RATIOS", "validate_ratios",
    "macro_grams", "protein_target", "meal_split", "macro_summary",
]
