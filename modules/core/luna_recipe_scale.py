"""luna_recipe_scale — تحجيم الوصفة.

تحجيم مكونات الوصفة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def scale_recipe(ingredients, factor):
        "يحجم المكونات بمعامل."
        factor = float(factor)
        if factor <= 0:
                raise ValueError("factor must be positive")
        return {name: round(quantity * factor, 3) for name, quantity in ingredients.items()}


def servings_factor(original, desired):
        "معامل التحجيم من عدد حصص."
        original = int(original)
        desired = int(desired)
        if original <= 0 or desired <= 0:
                raise ValueError("servings must be positive")
        return desired / original


def scale_for_servings(ingredients, original_servings, desired_servings):
        "يحجم لعدد حصص محدد."
        return scale_recipe(ingredients, servings_factor(original_servings, desired_servings))


def unit_conversion(quantity, from_unit, to_unit):
        "تحويل وحدات مطبخ شائعة."
        to_grams = {
                "g": 1.0, "kg": 1000.0, "oz": 28.3495, "lb": 453.592,
                "ml": 1.0, "l": 1000.0, "cup": 240.0, "tbsp": 15.0, "tsp": 5.0,
        }
        weight_units = {"g", "kg", "oz", "lb"}
        volume_units = {"ml", "l", "cup", "tbsp", "tsp"}
        if from_unit not in to_grams or to_unit not in to_grams:
                raise ValueError("unknown unit")
        same_kind = (from_unit in weight_units) == (to_unit in weight_units)
        if not same_kind:
                raise ValueError("incompatible units")
        grams = quantity * to_grams[from_unit]
        return round(grams / to_grams[to_unit], 3)


def ingredient_totals(recipes_ingredients):
        "يجمع مكونات وصفات متعددة."
        totals = {}
        for ingredients in recipes_ingredients:
                for name, quantity in ingredients.items():
                        totals[name] = totals.get(name, 0) + quantity
        return {name: round(quantity, 3) for name, quantity in sorted(totals.items())}


__all__ = [
    "scale_recipe", "servings_factor", "scale_for_servings",
    "unit_conversion", "ingredient_totals",
]
