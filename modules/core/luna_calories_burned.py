"""luna_calories_burned — السعرات المحروقة.

معادلات MET مبسطة للأنشطة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

MET_VALUES = {
    "walking": 3.5,
    "running": 9.8,
    "cycling": 7.5,
    "swimming": 8.3,
    "yoga": 2.5,
    "weight_training": 5.0,
}


def met_value(activity):
        "قيمة MET لنشاط."
        if activity not in MET_VALUES:
                raise KeyError("unknown activity")
        return MET_VALUES[activity]


def burned(activity, minutes, weight_kg):
        "سعرات محروقة = MET × 3.5 × وزن/200 × دقائق."
        minutes = float(minutes)
        weight_kg = float(weight_kg)
        if minutes < 0 or weight_kg <= 0:
                raise ValueError("invalid values")
        met = met_value(activity)
        return round(met * 3.5 * weight_kg / 200 * minutes, 1)


def session_total(activities, weight_kg):
        "مجموع جلسة متعددة الأنشطة [(نشاط, دقائق), ...]."
        weight_kg = float(weight_kg)
        if weight_kg <= 0:
                raise ValueError("weight must be positive")
        total = 0.0
        for activity, minutes in activities:
                total += burned(activity, minutes, weight_kg)
        return round(total, 1)


def per_km_equivalent(activity, minutes, weight_kg, km):
        "سعرات لكل كيلومتر مكافئ."
        km = float(km)
        if km <= 0:
                raise ValueError("km must be positive")
        total = burned(activity, minutes, weight_kg)
        return round(total / km, 1)


def intensity_band(met):
        "تصنيف شدة النشاط بقيمة MET."
        met = float(met)
        if met <= 0:
                raise ValueError("met must be positive")
        if met < 3:
                return "light"
        if met < 6:
                return "moderate"
        return "vigorous"


__all__ = [
    "MET_VALUES", "met_value", "burned", "session_total",
    "per_km_equivalent", "intensity_band",
]
