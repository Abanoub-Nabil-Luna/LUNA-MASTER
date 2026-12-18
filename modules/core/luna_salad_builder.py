"""luna_salad_builder — باني السلطة.

تركيب سلطة بالسعرات والتغليفة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

SALAD_ITEMS = {
    "lettuce": 15,
    "tomato": 22,
    "cucumber": 16,
    "feta": 260,
    "chicken_strips": 165,
    "olives": 115,
    "croutons": 120,
    "quinoa": 120,
}

DRESSINGS = {
    "olive_oil": 120,
    "lemon": 5,
    "ranch": 130,
    "balsamic": 45,
}


def salad_calories(items):
        "سعرات السلطة."
        return sum(SALAD_ITEMS[item] for item in items)


def with_dressing(items, dressing):
        "سعرات مع التغليفة."
        if dressing not in DRESSINGS:
                raise KeyError("unknown dressing")
        return salad_calories(items) + DRESSINGS[dressing]


def protein_check(items):
        "هل تحتوي مصدر بروتين؟"
        proteins = ("feta", "chicken_strips", "quinoa")
        return any(item in proteins for item in items)


def crunch_factor(items):
        "عامل القرمشة (عدد المقرمشات)."
        crunchy = ("croutons", "cucumber")
        return sum(1 for item in items if item in crunchy)


def lighter_version(items):
        "اقتراح نسخة أخف (حذف أعلى صنف سعراتًا)."
        if len(items) < 2:
                return list(items)
        heaviest = max(items, key=lambda item: (SALAD_ITEMS[item], item))
        return [item for item in items if item != heaviest]


__all__ = [
    "SALAD_ITEMS", "DRESSINGS", "salad_calories",
    "with_dressing", "protein_check", "crunch_factor", "lighter_version",
]
