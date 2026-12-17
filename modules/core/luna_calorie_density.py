"""luna_calorie_density — كثافة السعرات.

مقارنة الأطعمة بكثافتها السعرية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def density(calories, grams):
        "كثافة سعرية (سعرات/جرام)."
        calories = float(calories)
        grams = float(grams)
        if grams <= 0:
                raise ValueError("grams must be positive")
        if calories < 0:
                raise ValueError("negative calories")
        return round(calories / grams, 3)


def classify(density_value):
        "تصنيف الكثافة: منخفضة/متوسطة/عالية."
        density_value = float(density_value)
        if density_value < 0:
                raise ValueError("negative density")
        if density_value < 1.5:
                return "low"
        if density_value <= 4.0:
                return "medium"
        return "high"


def rank_foods(foods):
        "ترتيب الأطعمة تصاعديًا بالكثافة [(اسم, سعرات, جرام), ...]."
        if not foods:
                return []
        scored = [(name, density(calories, grams)) for name, calories, grams in foods]
        scored.sort(key=lambda pair: pair[1])
        return scored


def volume_for_calories(calories, density_value):
        "الوزن المطلوب لبلوغ سعرات معينة."
        calories = float(calories)
        density_value = float(density_value)
        if calories < 0:
                raise ValueError("negative calories")
        if density_value <= 0:
                raise ValueError("density must be positive")
        return round(calories / density_value, 1)


def swap_savings(old_item, new_item):
        "السعرات الموفَّرة عند الاستبدال بنفس الوزن."
        (_on, oc, og) = old_item
        (_nn, nc, ng) = new_item
        if og != ng:
                raise ValueError("different weights")
        return round(float(oc) - float(nc), 1)


__all__ = ["density", "classify", "rank_foods", "volume_for_calories", "swap_savings"]
