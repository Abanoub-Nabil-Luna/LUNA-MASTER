"""luna_pasta_portions — حصص المكرونة.

حساب كميات المكرونة الجافة والمطبوخة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

DRY_G_PER_SERVING = 80
BOIL_MIN_PER_100G = 8


def dry_grams(servings):
        "غرام المكرونة الجافة."
        servings = int(servings)
        if servings <= 0:
                raise ValueError("servings must be positive")
        return servings * DRY_G_PER_SERVING


def cooked_grams(servings):
        "غرام المكرونة المطبوخة (تتضاعف)."
        return dry_grams(servings) * 2


def boil_minutes(grams):
        "دقائق السلق."
        grams = float(grams)
        if grams <= 0:
                raise ValueError("grams must be positive")
        blocks = grams / 100.0
        return round(blocks * BOIL_MIN_PER_100G, 1)


def water_liters(grams):
        "لترات ماء السلق."
        grams = float(grams)
        if grams <= 0:
                raise ValueError("grams must be positive")
        return round(max(grams / 100.0, 1.0), 1)


def sauce_ratio(servings, sauce_ml=60):
        "كمية الصوص بالمليلتر."
        servings = int(servings)
        if servings <= 0:
                raise ValueError("servings must be positive")
        sauce_ml = float(sauce_ml)
        if sauce_ml < 0:
                raise ValueError("negative sauce")
        return servings * sauce_ml


__all__ = [
    "DRY_G_PER_SERVING", "BOIL_MIN_PER_100G", "dry_grams",
    "cooked_grams", "boil_minutes", "water_liters", "sauce_ratio",
]
