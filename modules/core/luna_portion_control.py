"""luna_portion_control — ضبط الحصص.

حجم الحصة ويد الوجبة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def hand_portions():
        "دليل يد الوجبة (جرام تقريبي)."
        return {
            "protein_palm": 120,
            "carbs_fist": 150,
            "veg_two_hands": 200,
            "fat_thumb": 15,
        }


def plate_split():
        "نسب طبق الوجبة المتوازن."
        return {"veg": 0.5, "protein": 0.25, "carbs": 0.25}


def plate_grams(total_grams):
        "جرامات كل قسم من الطبق."
        total_grams = float(total_grams)
        if total_grams <= 0:
                raise ValueError("grams must be positive")
        split = plate_split()
        return {section: round(total_grams * ratio, 1) for section, ratio in split.items()}


def portion_warning(actual_g, recommended_g):
        "تحذير الحصة."
        actual_g = float(actual_g)
        recommended_g = float(recommended_g)
        if recommended_g <= 0 or actual_g < 0:
                raise ValueError("invalid values")
        ratio_value = actual_g / recommended_g
        if ratio_value > 1.5:
            return "oversized"
        if ratio_value < 0.5:
            return "tiny"
        return "ok"


def daily_plate_count(calories, meal_cal=500):
        "عدد أطباق الوجبة اليومية."
        calories = float(calories)
        meal_cal = float(meal_cal)
        if calories < 0 or meal_cal <= 0:
                raise ValueError("invalid values")
        return int(round(calories / meal_cal))


__all__ = [
    "hand_portions", "plate_split", "plate_grams",
    "portion_warning", "daily_plate_count",
]
