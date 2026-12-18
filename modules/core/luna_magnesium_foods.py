"""luna_magnesium_foods — أطعمة المغنيسيوم.

مصادر المغنيسيوم والنوم والعضلات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

MG_MG_PER_100 = {
    "pumpkin_seeds": 262.0,
    "almonds": 270.0,
    "spinach": 79.0,
    "dark_chocolate": 228.0,
    "black_beans": 70.0,
    "avocado": 29.0,
}

DAILY_TARGET = 400.0


def magnesium_mg(food, grams):
        "ملليغرام مغنيسيوم لكمية طعام."
        if food not in MG_MG_PER_100:
                raise KeyError("unknown food")
        grams = float(grams)
        if grams < 0:
                raise ValueError("negative grams")
        return round(MG_MG_PER_100[food] * grams / 100, 1)


def handful_snack(food):
        "مغنيسيوم حصة 30 جم."
        return magnesium_mg(food, 30)


def deficiency_risk(intake_mg):
        "خطر النقص."
        intake_mg = float(intake_mg)
        if intake_mg < 0:
                raise ValueError("negative intake")
        ratio = intake_mg / DAILY_TARGET
        if ratio >= 0.9:
            return "low"
        if ratio >= 0.6:
            return "moderate"
        return "high"


def snack_combo(foods):
        "مجموع سناك مغنيسيوم."
        return round(sum(magnesium_mg(food, 30) for food in foods), 1)


def ranking():
        "ترتيب المصادر تنازليًا [(طعام, مغنيسيوم/100جم), ...]."
        scored = sorted(MG_MG_PER_100.items(), key=lambda pair: (-pair[1], pair[0]))
        return scored


__all__ = [
    "MG_MG_PER_100", "DAILY_TARGET", "magnesium_mg",
    "handful_snack", "deficiency_risk", "snack_combo", "ranking",
]
