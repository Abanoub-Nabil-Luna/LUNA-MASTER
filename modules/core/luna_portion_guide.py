"""luna_portion_guide — دليل الحصص.

أحجام الحصص الغذائية المناسبة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

HAND_SIZES = {
    "palm": {"protein_g": 30},
    "fist": {"carbs_g": 40},
    "thumb": {"fat_g": 10},
    "cupped_hand": {"veg_g": 80},
}


def portion_for(hand):
        "حصة اليد."
        if hand not in HAND_SIZES:
                raise KeyError("unknown hand")
        return dict(HAND_SIZES[hand])


def grams_for_macros(calories, ratios=None):
        "غرامات لكل مغذي."
        ratios = ratios or {"protein": 0.3, "carbs": 0.45, "fat": 0.25}
        if abs(sum(ratios.values()) - 1.0) > 0.01:
                raise ValueError("ratios must sum to 1")
        calories = float(calories)
        if calories < 0:
                raise ValueError("negative calories")
        return {
            "protein": round(calories * ratios["protein"] / 4, 1),
            "carbs": round(calories * ratios["carbs"] / 4, 1),
            "fat": round(calories * ratios["fat"] / 9, 1),
        }


def plate_visual(veg, protein, carbs):
        "تقييم توزيع الطبق."
        veg = float(veg)
        protein = float(protein)
        carbs = float(carbs)
        total = veg + protein + carbs
        if total <= 0:
                raise ValueError("total must be positive")
        veg_pct = veg / total
        if veg_pct >= 0.5:
            return "good"
        if veg_pct >= 0.25:
            return "ok"
        return "low_veg"


def servings_adjust(base, activity):
        "تعديل الحصص بالنشاط."
        base = int(base)
        factors = {"rest": 0.8, "normal": 1.0, "training": 1.2}
        if activity not in factors:
                raise KeyError("unknown activity")
        if base < 0:
                raise ValueError("negative base")
        return round(base * factors[activity], 1)


__all__ = [
    "HAND_SIZES", "portion_for", "grams_for_macros",
    "plate_visual", "servings_adjust",
]
