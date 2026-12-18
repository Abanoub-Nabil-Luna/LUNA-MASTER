"""luna_protein_sources — مصادر البروتين.

بروتين الأطعمة والوجبة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

PROTEIN_G_PER_100 = {
    "chicken_breast": 31.0,
    "eggs": 13.0,
    "tofu": 8.0,
    "lentils": 9.0,
    "greek_yogurt": 10.0,
    "tuna": 25.0,
    "chickpeas": 19.0,
}

PER_MEAL_TARGET = 25.0


def protein_g(food, grams):
        "جرامات بروتين لكمية طعام."
        if food not in PROTEIN_G_PER_100:
                raise KeyError("unknown food")
        grams = float(grams)
        if grams < 0:
                raise ValueError("negative grams")
        return round(PROTEIN_G_PER_100[food] * grams / 100, 1)


def meal_protein(entries):
        "بروتين الوجبة."
        return round(sum(protein_g(food, grams) for food, grams in entries), 1)


def meal_verdict(meal_protein_value):
        "هل الوجبة غنية بالبروتين؟"
        meal_protein_value = float(meal_protein_value)
        if meal_protein_value < 0:
                raise ValueError("negative value")
        if meal_protein_value >= PER_MEAL_TARGET:
            return "rich"
        if meal_protein_value >= 10:
            return "moderate"
        return "light"


def cheapest_per_gram(entries):
        "أعلى بروتين لكل 100 جم في القائمة أو None."
        if not entries:
                return None
        scored = [(food, protein_g(food, 100)) for food, _grams in entries]
        return max(scored, key=lambda pair: pair[1])[0]


def protein_density(food):
        "بروتين كل 100 جم."
        if food not in PROTEIN_G_PER_100:
                raise KeyError("unknown food")
        return PROTEIN_G_PER_100[food]


__all__ = [
    "PROTEIN_G_PER_100", "PER_MEAL_TARGET", "protein_g",
    "meal_protein", "meal_verdict", "cheapest_per_gram", "protein_density",
]
