"""luna_batch_breakfast — فطور الدُفعات.

تجهيز فطور أسبوعي مسبقًا. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

RECIPES = {
    "muffin_eggs": {"batch": 12, "calories_each": 90},
    "granola_bars": {"batch": 10, "calories_each": 120},
    "pancake_stack": {"batch": 8, "calories_each": 110},
}


def batch_size(recipe):
        "عدد القطع في الدفعة."
        if recipe not in RECIPES:
                raise KeyError("unknown recipe")
        return RECIPES[recipe]["batch"]


def week_coverage(recipe):
        "هل تغطي الدفعة أسبوعًا (7 أيام)؟"
        return batch_size(recipe) >= 7


def batch_calories(recipe, pieces):
        "سعرات عدد قطع."
        pieces = int(pieces)
        if pieces < 0:
                raise ValueError("negative pieces")
        if pieces > batch_size(recipe):
                raise ValueError("more than batch")
        return pieces * RECIPES[recipe]["calories_each"]


def prep_days(recipe):
        "أيام التغطية الفعلية."
        return batch_size(recipe)


def prep_plan(recipes):
        "خطة تحضير أسبوعية."
        if not isinstance(recipes, list) or not recipes:
                raise ValueError("recipes must be non-empty list")
        plan = []
        for recipe in recipes:
                if recipe not in RECIPES:
                        raise KeyError("unknown recipe")
                plan.append({
                    "recipe": recipe,
                    "pieces": RECIPES[recipe]["batch"],
                    "total_calories": RECIPES[recipe]["batch"] * RECIPES[recipe]["calories_each"],
                })
        return plan


__all__ = [
    "RECIPES", "batch_size", "week_coverage",
    "batch_calories", "prep_days", "prep_plan",
]
