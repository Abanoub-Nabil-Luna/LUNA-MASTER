"""luna_meal_prep — تخطيط إعداد الوجبات.

دفعات وعُلَب وجداول تحضير. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def batches_needed(recipe_servings, days):
        "عدد الدفعات لتغطية الأيام (حصة لليوم)."
        recipe_servings = int(recipe_servings)
        days = int(days)
        if recipe_servings <= 0 or days < 0:
                raise ValueError("invalid input")
        return (days + recipe_servings - 1) // recipe_servings


def containers_needed(total_portions, container_size):
        "عدد العلب اللازمة."
        total_portions = int(total_portions)
        container_size = int(container_size)
        if container_size <= 0 or total_portions < 0:
                raise ValueError("invalid input")
        return (total_portions + container_size - 1) // container_size


def prep_schedule(batches, prep_days):
        "توزيع الدفعات على أيام التحضير بالتساوي."
        batches = int(batches)
        prep_days = int(prep_days)
        if prep_days <= 0:
                raise ValueError("prep_days must be positive")
        if batches < 0:
                raise ValueError("negative batches")
        base, rem = divmod(batches, prep_days)
        return [base + 1 if i < rem else base for i in range(prep_days)]


def portion_cost(total_cost, portions):
        "تكلفة الحصة."
        total_cost = float(total_cost)
        portions = int(portions)
        if portions <= 0:
                raise ValueError("portions must be positive")
        return round(total_cost / portions, 2)


def shopping_scale(recipe_grams, batches):
        "تكبير كمية مكوّن بعدد الدفعات."
        recipe_grams = float(recipe_grams)
        batches = int(batches)
        if batches < 0:
                raise ValueError("negative batches")
        return round(recipe_grams * batches, 2)


__all__ = [
    "batches_needed", "containers_needed", "prep_schedule",
    "portion_cost", "shopping_scale",
]
