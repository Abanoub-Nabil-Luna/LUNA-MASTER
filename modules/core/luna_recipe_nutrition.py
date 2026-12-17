"""luna_recipe_nutrition — تغذية الوصفة.

سعرات وماكروز لوصفة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def recipe_calories(ingredients):
        "مجموع سعرات الوصفة؛ ingredients: [(اسم, جرام, سعرات/100جم), ...]."
        total = 0.0
        for _name, grams, per_100g in ingredients:
                grams = float(grams)
                per_100g = float(per_100g)
                if grams < 0 or per_100g < 0:
                        raise ValueError("negative values")
                total += grams * per_100g / 100
        return round(total, 1)


def per_serving(total_calories, servings):
        "سعرات الحصة."
        total_calories = float(total_calories)
        servings = int(servings)
        if servings <= 0:
                raise ValueError("servings must be positive")
        return round(total_calories / servings, 1)


def macros_from_grams(protein_g, carbs_g, fat_g):
        "سعرات الماكروز (4/4/9)."
        protein_g = float(protein_g)
        carbs_g = float(carbs_g)
        fat_g = float(fat_g)
        if min(protein_g, carbs_g, fat_g) < 0:
                raise ValueError("negative grams")
        return round(protein_g * 4 + carbs_g * 4 + fat_g * 9, 1)


def calories_density(calories, grams):
        "كثافة سعرية (سعرات/جرام)."
        calories = float(calories)
        grams = float(grams)
        if grams <= 0:
                raise ValueError("grams must be positive")
        return round(calories / grams, 3)


def lightest_ingredient(ingredients):
        "المكوّن الأقل سعرات/100جم."
        if not ingredients:
                return None
        return min(ingredients, key=lambda item: item[2])


__all__ = [
    "recipe_calories", "per_serving", "macros_from_grams",
    "calories_density", "lightest_ingredient",
]
