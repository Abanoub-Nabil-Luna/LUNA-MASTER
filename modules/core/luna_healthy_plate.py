"""luna_healthy_plate — طبق الأكل الصحي.

تقسيم الطبق الصحي حسب نسب المجموعات الغذائية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

PLATE_RULES = {
    "vegetables": 0.5,
    "protein": 0.25,
    "carbs": 0.25,
}


def validate_portions(portions):
        "التحقق من صحة نسب الأجزاء."
        if not isinstance(portions, dict) or not portions:
                raise ValueError("portions must be non-empty dict")
        total = sum(float(v) for v in portions.values())
        if total <= 0:
                raise ValueError("total must be positive")
        return round(total, 4)


def build_plate(total_calories):
        "توزيع السعرات على أجزاء الطبق."
        total_calories = float(total_calories)
        if total_calories <= 0:
                raise ValueError("calories must be positive")
        plate = {}
        for group, ratio in PLATE_RULES.items():
                plate[group] = round(total_calories * ratio, 1)
        return plate


def missing_group(portions):
        "المجموعات الغائبة عن الطبق."
        if not isinstance(portions, dict):
                raise ValueError("portions must be dict")
        return sorted(g for g in PLATE_RULES if g not in portions or float(portions[g]) <= 0)


def plate_score(portions):
        "تقييم الطبق من 100."
        if not isinstance(portions, dict):
                raise ValueError("portions must be dict")
        total = sum(float(portions.get(g, 0)) for g in PLATE_RULES)
        if total <= 0:
                return 0.0
        score = 0.0
        for group, ideal in PLATE_RULES.items():
                actual = float(portions.get(group, 0)) / total
                score += max(0.0, 100 / len(PLATE_RULES) * (1 - abs(actual - ideal) / ideal))
        return round(min(score, 100.0), 1)


def advice(portions):
        "نصيحة تحسين الطبق."
        missing = missing_group(portions)
        if missing:
                return "add_" + missing[0]
        return "balanced"


__all__ = [
    "PLATE_RULES", "validate_portions", "build_plate",
    "missing_group", "plate_score", "advice",
]
