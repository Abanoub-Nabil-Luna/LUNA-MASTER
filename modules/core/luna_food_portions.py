"""luna_food_portions — حصص الأطعمة.

مقادير الحصص القياسية بالجرام. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

STANDARD_PORTIONS = {
    "rice_cooked": 180,
    "bread_slice": 30,
    "meat": 120,
    "fish": 120,
    "vegetables": 150,
    "fruit": 120,
    "milk": 240,
    "cheese": 30,
    "nuts": 28,
    "oil": 14,
}


def portion_grams(food):
        "حصة قياسية بالجرام."
        if food not in STANDARD_PORTIONS:
                raise KeyError("unknown food")
        return STANDARD_PORTIONS[food]


def portions_equivalent(food, grams):
        "كم حصة قياسية في الكمية المعطاة."
        standard = float(portion_grams(food))
        grams = float(grams)
        if grams < 0:
                raise ValueError("negative grams")
        return round(grams / standard, 2)


def portions_to_grams(food, portions):
        "تحويل عدد الحصص إلى جرامات."
        standard = float(portion_grams(food))
        portions = float(portions)
        if portions < 0:
                raise ValueError("negative portions")
        return round(standard * portions, 1)


def compare_portions(food_a, food_b):
        "نسبة حصة أول إلى ثانٍ."
        a = float(portion_grams(food_a))
        b = float(portion_grams(food_b))
        return round(a / b, 2)


def daily_servings_plan(plan):
        "مجموع جرامات خطة يومية {طعام: حصص}."
        total = 0.0
        for food, portions in plan.items():
                total += portion_grams(food) * float(portions)
        return round(total, 1)


__all__ = [
    "STANDARD_PORTIONS", "portion_grams", "portions_equivalent",
    "portions_to_grams", "compare_portions", "daily_servings_plan",
]
