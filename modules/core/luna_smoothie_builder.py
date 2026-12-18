"""luna_smoothie_builder — باني السموذي.

تركيب سموذي بالسعرات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

INGREDIENTS = {
    "banana": 105,
    "berries": 70,
    "mango": 100,
    "spinach": 7,
    "yogurt": 100,
    "milk": 120,
    "peanut_butter": 190,
    "protein_powder": 120,
    "honey": 60,
}


def smoothie_calories(items):
        "سعرات السموذي."
        return sum(INGREDIENTS[item] for item in items)


def smoothie_verdict(total_calories):
        "تصنيف السموذي."
        total_calories = float(total_calories)
        if total_calories < 0:
                raise ValueError("negative calories")
        if total_calories <= 250:
            return "light"
        if total_calories <= 500:
            return "balanced"
        return "heavy"


def protein_boost(items, scoops=1):
        "إضافة مسحوق بروتين."
        scoops = int(scoops)
        if scoops <= 0:
                raise ValueError("scoops must be positive")
        return smoothie_calories(items) + scoops * INGREDIENTS["protein_powder"]


def greens_ratio(items):
        "نسبة الخضروات الورقية (0-1)."
        if not items:
                return 0.0
        greens = ("spinach",)
        count = sum(1 for item in items if item in greens)
        return round(count / len(items), 2)


def lightest_combo(target_calories, max_items=2):
        "أخف تركيبة ضمن الهدف."
        target_calories = float(target_calories)
        max_items = int(max_items)
        if target_calories < 0 or max_items <= 0:
                raise ValueError("invalid values")
        sorted_items = sorted(INGREDIENTS.items(), key=lambda pair: (pair[1], pair[0]))
        combo = []
        total = 0
        for name, calories in sorted_items:
                if len(combo) >= max_items:
                        break
                if total + calories <= target_calories:
                        combo.append(name)
                        total += calories
        return combo


__all__ = [
    "INGREDIENTS", "smoothie_calories", "smoothie_verdict",
    "protein_boost", "greens_ratio", "lightest_combo",
]
