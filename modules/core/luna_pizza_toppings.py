"""luna_pizza_toppings — إضافات البيتزا.

إضافات البيتزا وسعراتها. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

TOPPINGS = {
    "mushroom": 20,
    "pepperoni": 130,
    "olives": 45,
    "extra_cheese": 150,
    "onion": 25,
    "peppers": 30,
    "chicken": 110,
}


def pizza_calories(base_calories, toppings):
        "سعرات البيتزا."
        base_calories = float(base_calories)
        if base_calories < 0:
                raise ValueError("negative base")
        return int(round(base_calories + sum(TOPPINGS[t] for t in toppings)))


def veggie_count(toppings):
        "عدد الإضافات النباتية."
        veggies = ("mushroom", "olives", "onion", "peppers")
        return sum(1 for topping in toppings if topping in veggies)


def meat_lover(toppings):
        "هل هي بيتزا لحوم؟"
        meats = ("pepperoni", "chicken")
        return any(topping in meats for topping in toppings)


def overload_warning(toppings, max_toppings=3):
        "تحذير الإضافات الزائدة."
        max_toppings = int(max_toppings)
        if max_toppings <= 0:
                raise ValueError("limit must be positive")
        return len(toppings) > max_toppings


def half_and_half(left_toppings, right_toppings):
        "سعرات النصفين مقابل البيتزا كاملة الإضافات."
        full = pizza_calories(0, left_toppings) + pizza_calories(0, right_toppings)
        return round(full / 2, 1)


__all__ = [
    "TOPPINGS", "pizza_calories", "veggie_count",
    "meat_lover", "overload_warning", "half_and_half",
]
