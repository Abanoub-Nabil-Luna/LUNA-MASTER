"""luna_lunch_walk — مشي الغداء.

نزهة منتصف اليوم. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

DEFAULT_MINUTES = 20


def loop_distance(minutes, speed_kmh=5.0):
        "مسافة المشي."
        minutes = float(minutes)
        speed_kmh = float(speed_kmh)
        if minutes < 0 or speed_kmh <= 0:
                raise ValueError("invalid values")
        return round(speed_kmh * minutes / 60, 2)


def calories_walked(minutes, weight_kg):
        "سعرات المشي."
        minutes = float(minutes)
        weight_kg = float(weight_kg)
        if minutes < 0 or weight_kg <= 0:
                raise ValueError("invalid values")
        return round(minutes * 0.05 * weight_kg, 1)


def streak_week(daily_walked):
        "أيام المشي في الأسبوع."
        return sum(1 for minutes in daily_walked if float(minutes) >= DEFAULT_MINUTES)


def best_slot(lunch_break_minutes, eat_minutes):
        "أطول وقت مشي متاح."
        lunch_break_minutes = float(lunch_break_minutes)
        eat_minutes = float(eat_minutes)
        if lunch_break_minutes < 0 or eat_minutes < 0:
                raise ValueError("negative minutes")
        return max(lunch_break_minutes - eat_minutes, 0.0)


def weekly_distance(daily_minutes, speed_kmh=5.0):
        "مسافة أسبوع كامل."
        total = sum(float(minutes) for minutes in daily_minutes)
        return round(speed_kmh * total / 60, 2)


__all__ = [
    "DEFAULT_MINUTES", "loop_distance", "calories_walked",
    "streak_week", "best_slot", "weekly_distance",
]
