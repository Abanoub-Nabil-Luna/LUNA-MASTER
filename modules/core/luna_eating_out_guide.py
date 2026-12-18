"""luna_eating_out_guide — دليل الأكل الخارج.

اختيارات ذكية في المطاعم. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

MENU_ITEMS = {
    "grilled_chicken": 400,
    "burger": 800,
    "salad": 250,
    "fries": 380,
    "grilled_fish": 350,
    "pasta_cream": 700,
}


def best_choice(calories_limit):
        "أفضل اختيار تحت سقف سعرات."
        calories_limit = float(calories_limit)
        if calories_limit < 0:
                raise ValueError("negative limit")
        candidates = [(name, calories) for name, calories in MENU_ITEMS.items() if calories <= calories_limit]
        if not candidates:
                return None
        return min(candidates, key=lambda pair: (pair[1], pair[0]))[0]


def worst_choice():
        "أعلى عنصر سعراتًا."
        return max(MENU_ITEMS.items(), key=lambda pair: pair[1])[0]


def swap_savings(old_item, new_item):
        "السعرات الموفرة عند الاستبدال."
        if old_item not in MENU_ITEMS or new_item not in MENU_ITEMS:
                raise KeyError("unknown item")
        return MENU_ITEMS[old_item] - MENU_ITEMS[new_item]


def combo_verdict(total):
        "حكم الوجبة."
        total = float(total)
        if total < 0:
                raise ValueError("negative total")
        if total < 600:
                return "reasonable"
        if total <= 900:
                return "indulgent"
        return "over"


def share_dish(calories, people):
        "نصيب الشخص."
        calories = float(calories)
        people = int(people)
        if people <= 0:
                raise ValueError("people must be positive")
        if calories < 0:
                raise ValueError("negative calories")
        return round(calories / people, 1)


__all__ = [
    "MENU_ITEMS", "best_choice", "worst_choice",
    "swap_savings", "combo_verdict", "share_dish",
]
