"""luna_cycling_distance — مسافة الدراجة.

تتبع رحلات الدراجة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

WHEEL_CIRC_M = 2.1


def wheel_revolutions(distance_km):
        "دورات العجلة."
        distance_km = float(distance_km)
        if distance_km < 0:
                raise ValueError("negative distance")
        return int(distance_km * 1000 / WHEEL_CIRC_M)


def average_speed(distance_km, minutes):
        "متوسط السرعة."
        if minutes <= 0:
                raise ValueError("time must be positive")
        distance_km = float(distance_km)
        if distance_km < 0:
                raise ValueError("negative distance")
        return round(distance_km / (minutes / 60.0), 1)


def calories_burned(distance_km, weight_kg):
        "سعرات تقديرية للدراجة."
        distance_km = float(distance_km)
        weight_kg = float(weight_kg)
        if distance_km < 0 or weight_kg <= 0:
                raise ValueError("bad input")
        return round(distance_km * weight_kg * 0.6, 1)


def weekly_distance(rides):
        "مسافة الأسبوع."
        if not isinstance(rides, list) or not rides:
                raise ValueError("rides must be non-empty list")
        return round(sum(float(r) for r in rides), 1)


def longest_ride(rides):
        "أطول رحلة."
        if not isinstance(rides, list) or not rides:
                raise ValueError("rides must be non-empty list")
        return max(float(r) for r in rides)


__all__ = [
    "WHEEL_CIRC_M", "wheel_revolutions", "average_speed",
    "calories_burned", "weekly_distance", "longest_ride",
]
