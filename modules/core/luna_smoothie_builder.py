"""luna_smoothie_builder — بناء السموذي.

تركيب وصفات سموذي متوازنة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

BASES = {
    "milk": 120,
    "almond_milk": 40,
    "yogurt": 100,
    "water": 0,
}

FRUITS = {
    "banana": 105,
    "mango": 100,
    "berries": 60,
    "apple": 80,
}


def base_calories(base):
        "سعرات القاعدة."
        if base not in BASES:
                raise KeyError("unknown base")
        return BASES[base]


def fruit_calories(fruit):
        "سعرات الفاكهة."
        if fruit not in FRUITS:
                raise KeyError("unknown fruit")
        return FRUITS[fruit]


def smoothie_calories(base, fruits):
        "سعرات السموذي."
        total = base_calories(base)
        if not isinstance(fruits, list):
                raise ValueError("fruits must be a list")
        for fruit in fruits:
                total += fruit_calories(fruit)
        return total


def validate_recipe(base, fruits):
        "التحقق من الوصفة."
        base_calories(base)
        if not isinstance(fruits, list) or not fruits:
                raise ValueError("need at least one fruit")
        return True


def recipe_score(base, fruits, max_calories=300):
        "درجة الوصفة."
        validate_recipe(base, fruits)
        calories = smoothie_calories(base, fruits)
        if calories <= max_calories * 0.5:
            return "light"
        if calories <= max_calories:
            return "balanced"
        return "heavy"


__all__ = [
    "BASES", "FRUITS", "base_calories",
    "fruit_calories", "smoothie_calories", "validate_recipe", "recipe_score",
]
