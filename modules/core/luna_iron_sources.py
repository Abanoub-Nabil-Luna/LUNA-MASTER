"""luna_iron_sources — مصادر الحديد.

الحديد في الأغذية وامتصاصه. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

IRON_MG_PER_100G = {
    "spinach": 2.7,
    "beef": 2.6,
    "lentils": 3.3,
    "tofu": 5.4,
    "pumpkin_seeds": 8.8,
}

ABSORPTION_FACTOR = {
    "heme": 0.25,
    "non_heme": 0.08,
}


def iron_mg(food, grams):
        "حديد الكمية."
        if food not in IRON_MG_PER_100G:
                raise KeyError("unknown food")
        grams = float(grams)
        if grams < 0:
                raise ValueError("negative grams")
        return round(IRON_MG_PER_100G[food] * grams / 100.0, 2)


def absorbed(iron_mg, iron_type="non_heme"):
        "الحديد الممتص."
        if iron_type not in ABSORPTION_FACTOR:
                raise KeyError("unknown iron type")
        iron_mg = float(iron_mg)
        if iron_mg < 0:
                raise ValueError("negative iron")
        return round(iron_mg * ABSORPTION_FACTOR[iron_type], 2)


def vitamin_c_boost(iron_mg, has_vitamin_c):
        "تأثير فيتامين سي على الامتصاص."
        iron_mg = float(iron_mg)
        if iron_mg < 0:
                raise ValueError("negative iron")
        base = absorbed(iron_mg)
        if has_vitamin_c:
                return round(base * 2.5, 2)
        return base


def day_plan(foods, iron_type="non_heme"):
        "خطة يومية."
        if not isinstance(foods, dict) or not foods:
                raise ValueError("foods must be non-empty dict")
        total = 0.0
        for food, grams in foods.items():
                total += iron_mg(food, grams)
        return {
            "total_mg": round(total, 2),
            "absorbed_mg": absorbed(total, iron_type),
        }


def best_plant_sources():
        "أفضل المصادر النباتية."
        return sorted(IRON_MG_PER_100G, key=lambda f: -IRON_MG_PER_100G[f])


__all__ = [
    "IRON_MG_PER_100G", "ABSORPTION_FACTOR", "iron_mg",
    "absorbed", "vitamin_c_boost", "day_plan", "best_plant_sources",
]
