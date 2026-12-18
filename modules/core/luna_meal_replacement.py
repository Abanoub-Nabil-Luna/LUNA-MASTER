"""luna_meal_replacement — بدائل الوجبات.

تقييم بدائل الوجبات الجاهزة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

PROTEIN_MIN_G = 15.0
FIBER_MIN_G = 3.0
SUGAR_MAX_G = 15.0
CALORIE_RANGE = (250.0, 600.0)


def passes_checks(protein_g, fiber_g, sugar_g, calories):
        "فحص شامل للبديل."
        protein_g = float(protein_g)
        fiber_g = float(fiber_g)
        sugar_g = float(sugar_g)
        calories = float(calories)
        if min(protein_g, fiber_g, sugar_g, calories) < 0:
                raise ValueError("negative values")
        checks = {
            "protein_ok": protein_g >= PROTEIN_MIN_G,
            "fiber_ok": fiber_g >= FIBER_MIN_G,
            "sugar_ok": sugar_g <= SUGAR_MAX_G,
            "calories_ok": CALORIE_RANGE[0] <= calories <= CALORIE_RANGE[1],
        }
        return checks


def replacement_score(protein_g, fiber_g, sugar_g, calories):
        "درجة البديل من 100."
        checks = passes_checks(protein_g, fiber_g, sugar_g, calories)
        return round(sum(1 for ok in checks.values() if ok) / len(checks) * 100.0, 1)


def verdict(score):
        "الحكم على البديل."
        score = float(score)
        if score < 0 or score > 100:
                raise ValueError("score must be 0..100")
        if score >= 75:
            return "recommended"
        if score >= 50:
            return "acceptable"
        return "avoid"


def weekly_usage(days):
        "حد استخدام أسبوعي معقول."
        days = int(days)
        if days < 0 or days > 7:
                raise ValueError("days must be 0..7")
        if days <= 2:
            return "reasonable"
        if days <= 4:
            return "pushing_it"
        return "too_many"


def compare_products(products):
        "مقارنة منتجات."
        if not isinstance(products, dict) or len(products) < 2:
                raise ValueError("need at least two products")
        scored = {}
        for name, values in products.items():
                scored[name] = replacement_score(*values)
        return sorted(scored.items(), key=lambda pair: (-pair[1], pair[0]))


__all__ = [
    "PROTEIN_MIN_G", "FIBER_MIN_G", "SUGAR_MAX_G", "CALORIE_RANGE",
    "passes_checks", "replacement_score", "verdict",
    "weekly_usage", "compare_products",
]
