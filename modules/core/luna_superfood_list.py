"""luna_superfood_list — قائمة السوبر فود.

تصنيف الأطعمة عالية الكثافة الغذائية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

NUTRIENT_DENSITY = {
    "kale": 100.0,
    "sardines": 90.0,
    "blueberries": 85.0,
    "eggs": 78.0,
    "quinoa": 72.0,
    "greek_yogurt": 68.0,
}


def density(food):
        "الكثافة الغذائية."
        if food not in NUTRIENT_DENSITY:
                raise KeyError("unknown food")
        return NUTRIENT_DENSITY[food]


def tier(density_value):
        "فئة الغذاء."
        density_value = float(density_value)
        if density_value < 0 or density_value > 100:
                raise ValueError("density must be 0..100")
        if density_value >= 90:
            return "elite"
        if density_value >= 70:
            return "high"
        return "good"


def top_foods(n=3):
        "أفضل الأطعمة."
        n = int(n)
        if n <= 0:
                raise ValueError("n must be positive")
        ranked = sorted(NUTRIENT_DENSITY.items(), key=lambda pair: (-pair[1], pair[0]))
        return [food for food, _ in ranked[:n]]


def plate_mix(foods):
        "خلطة طبق متوازنة."
        if not isinstance(foods, list) or not foods:
                raise ValueError("foods must be non-empty list")
        values = []
        for food in foods:
                values.append(density(food))
        return {
            "average": round(sum(values) / len(values), 1),
            "best": max(values),
        }


def upgrade_suggestion(current):
        "اقتراح ترقية الغذاء."
        if current not in NUTRIENT_DENSITY:
                raise KeyError("unknown food")
        ranked = sorted(NUTRIENT_DENSITY.items(), key=lambda pair: (-pair[1], pair[0]))
        for food, value in ranked:
                if value > NUTRIENT_DENSITY[current]:
                        return food
        return "already_best"


__all__ = [
    "NUTRIENT_DENSITY", "density", "tier",
    "top_foods", "plate_mix", "upgrade_suggestion",
]
