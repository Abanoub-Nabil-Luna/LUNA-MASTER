"""luna_trans_fat_check — فحص الدهون المتحولة.

نسب الدهون المتحولة وحدودها. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

CALORIES_PER_G = 9.0
WHO_MAX_PCT = 1.0


def trans_fat_pct(trans_g, total_fat_g):
        "نسبة المتحولة من إجمالي الدهون."
        trans_g = float(trans_g)
        total_fat_g = float(total_fat_g)
        if trans_g < 0 or total_fat_g <= 0:
                raise ValueError("invalid values")
        return round(trans_g / total_fat_g * 100, 2)


def who_verdict(pct):
        "حكم منظمة الصحة العالمية."
        pct = float(pct)
        if pct < 0:
                raise ValueError("negative pct")
        return "ok" if pct < WHO_MAX_PCT else "over"


def energy_from_trans(trans_g):
        "سعرات الدهون المتحولة."
        trans_g = float(trans_g)
        if trans_g < 0:
                raise ValueError("negative grams")
        return round(trans_g * CALORIES_PER_G, 1)


def label_check(trans_g, serving_calories):
        "نسبة سعرات المتحولة من الحصة."
        trans_g = float(trans_g)
        serving_calories = float(serving_calories)
        if trans_g < 0 or serving_calories <= 0:
                raise ValueError("invalid values")
        trans_cal = trans_g * CALORIES_PER_G
        return round(trans_cal / serving_calories * 100, 2)


def safe_daily_room(trans_today, budget_g=2.2):
        "المتبقي من الميزانية اليومية."
        trans_today = float(trans_today)
        budget_g = float(budget_g)
        if trans_today < 0 or budget_g < 0:
                raise ValueError("negative values")
        return round(max(budget_g - trans_today, 0.0), 2)


__all__ = [
    "CALORIES_PER_G", "WHO_MAX_PCT", "trans_fat_pct",
    "who_verdict", "energy_from_trans", "label_check", "safe_daily_room",
]
