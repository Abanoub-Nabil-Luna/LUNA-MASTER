"""luna_weekly_menu — قائمة الطعام الأسبوعية.

بناء وجبات الأسبوع من قائمة وصفات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

DAYS = ["sat", "sun", "mon", "tue", "wed", "thu", "fri"]


def build_menu(recipes):
        "بناء قائمة أسبوعية بالتدوير."
        if not isinstance(recipes, list) or not recipes:
                raise ValueError("recipes must be non-empty list")
        menu = {}
        for i, day in enumerate(DAYS):
                menu[day] = recipes[i % len(recipes)]
        return menu


def menu_calories(menu, calories_db):
        "سعرات القائمة حسب قاعدة بيانات."
        if not isinstance(menu, dict):
                raise ValueError("menu must be dict")
        total = 0.0
        for day, recipe in menu.items():
                if recipe not in calories_db:
                        raise KeyError("unknown recipe: " + str(recipe))
                total += float(calories_db[recipe])
        return round(total, 1)


def repeat_count(menu):
        "عدد تكرار كل وصفة."
        if not isinstance(menu, dict):
                raise ValueError("menu must be dict")
        counts = {}
        for recipe in menu.values():
                counts[recipe] = counts.get(recipe, 0) + 1
        return counts


def most_repeated(menu):
        "الوصفة الأكثر تكرارًا."
        counts = repeat_count(menu)
        if not counts:
                return None
        return max(counts.items(), key=lambda pair: (pair[1], pair[0]))[0]


def shopping_needs(menu, ingredients_db):
        "المكونات المطلوبة للأسبوع."
        if not isinstance(menu, dict):
                raise ValueError("menu must be dict")
        needs = {}
        for recipe in sorted(set(menu.values())):
                if recipe not in ingredients_db:
                        raise KeyError("unknown recipe: " + str(recipe))
                for item in ingredients_db[recipe]:
                        needs[item] = needs.get(item, 0) + 1
        return needs


__all__ = [
    "DAYS", "build_menu", "menu_calories",
    "repeat_count", "most_repeated", "shopping_needs",
]
