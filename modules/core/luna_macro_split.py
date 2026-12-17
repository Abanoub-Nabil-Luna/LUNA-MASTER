"""luna_macro_split — توزيع الماكروز.

كربوهيدرات وبروتين ودهون. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

PRESETS = {
    "balanced": (40, 30, 30),
    "high_protein": (35, 40, 25),
    "low_carb": (20, 35, 45),
    "endurance": (55, 25, 20),
}


def preset_ratios(name):
        "نسب جاهزة بالاسم."
        if name not in PRESETS:
                raise KeyError("unknown preset")
        return PRESETS[name]


def split_calories(total_calories, ratios):
        "سعرات كل ماكرو من النسب (كربوهيدرات، بروتين، دهون)."
        total_calories = float(total_calories)
        if total_calories <= 0:
                raise ValueError("calories must be positive")
        if len(ratios) != 3:
                raise ValueError("need 3 ratios")
        ratios = [float(r) for r in ratios]
        if any(r < 0 for r in ratios):
                raise ValueError("negative ratio")
        s = sum(ratios)
        if s <= 0:
                raise ValueError("ratios sum must be positive")
        return [round(total_calories * r / s, 1) for r in ratios]


def grams_from_calories(calorie_list):
        "جرامات كل ماكرو (4/4/9 سعرات للجرام)."
        if len(calorie_list) != 3:
                raise ValueError("need 3 values")
        factors = [4.0, 4.0, 9.0]
        grams = []
        for calories, factor in zip(calorie_list, factors):
                calories = float(calories)
                if calories < 0:
                        raise ValueError("negative calories")
                grams.append(round(calories / factor, 1))
        return grams


def macro_calories(protein_g, carbs_g, fat_g):
        "سعرات من الجرامات."
        protein_g = float(protein_g)
        carbs_g = float(carbs_g)
        fat_g = float(fat_g)
        if min(protein_g, carbs_g, fat_g) < 0:
                raise ValueError("negative grams")
        return round(protein_g * 4 + carbs_g * 4 + fat_g * 9, 1)


def protein_target(weight_kg, per_kg=1.6):
        "هدف البروتين اليومي بالجرام."
        weight_kg = float(weight_kg)
        per_kg = float(per_kg)
        if weight_kg <= 0 or per_kg <= 0:
                raise ValueError("values must be positive")
        return round(weight_kg * per_kg, 1)


__all__ = [
    "PRESETS", "preset_ratios", "split_calories",
    "grams_from_calories", "macro_calories", "protein_target",
]
