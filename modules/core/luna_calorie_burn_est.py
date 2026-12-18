"""luna_calorie_burn_est — تقدير حرق السعرات.

تقدير السعرات المحروقة بالأنشطة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

MET_VALUES = {
    "walking": 3.5,
    "running": 9.8,
    "cycling": 7.5,
    "swimming": 8.3,
    "yoga": 3.0,
}


def burn_calories(activity, weight_kg, minutes):
        "سعرات الحرق بالنشاط."
        if activity not in MET_VALUES:
                raise KeyError("unknown activity")
        weight_kg = float(weight_kg)
        minutes = float(minutes)
        if weight_kg <= 0 or minutes < 0:
                raise ValueError("bad input")
        met = MET_VALUES[activity]
        return round(met * 3.5 * weight_kg / 200.0 * minutes, 1)


def total_burn(plan, weight_kg):
        "إجمالي حرق خطة."
        if not isinstance(plan, dict):
                raise ValueError("plan must be dict")
        total = 0.0
        for activity, minutes in plan.items():
                total += burn_calories(activity, weight_kg, minutes)
        return round(total, 1)


def intensest_activity():
        "النشاط الأعلى حرقًا."
        return max(MET_VALUES.items(), key=lambda pair: pair[1])[0]


def compare_activities(weight_kg, minutes):
        "مقارنة الأنشطة."
        weight_kg = float(weight_kg)
        minutes = float(minutes)
        if weight_kg <= 0 or minutes < 0:
                raise ValueError("bad input")
        return {
            activity: burn_calories(activity, weight_kg, minutes)
            for activity in sorted(MET_VALUES)
        }


__all__ = [
    "MET_VALUES", "burn_calories", "total_burn",
    "intensest_activity", "compare_activities",
]
