"""luna_run_pace — إيقاع الجري.

حساب إيقاع وسرعة الجري. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def pace_sec_per_km(distance_km, minutes):
        "الإيقاع بالثواني لكل كيلومتر."
        distance_km = float(distance_km)
        minutes = float(minutes)
        if distance_km <= 0 or minutes <= 0:
                raise ValueError("distance and time must be positive")
        return round(minutes * 60 / distance_km, 1)


def pace_display(distance_km, minutes):
        "عرض الإيقاع د:ث."
        seconds = int(pace_sec_per_km(distance_km, minutes))
        return str(seconds // 60) + ":" + str(seconds % 60).zfill(2)


def speed_kmh(distance_km, minutes):
        "السرعة بالكيلومتر/ساعة."
        minutes = float(minutes)
        if minutes <= 0:
                raise ValueError("time must be positive")
        distance_km = float(distance_km)
        if distance_km < 0:
                raise ValueError("negative distance")
        return round(distance_km / (minutes / 60.0), 2)


def estimated_time(distance_km, pace_seconds):
        "الزمن المتوقع."
        distance_km = float(distance_km)
        pace_seconds = float(pace_seconds)
        if distance_km < 0 or pace_seconds <= 0:
                raise ValueError("bad input")
        return round(distance_km * pace_seconds / 60.0, 1)


def race_prediction(distance_km, minutes, target_km):
        "توقع زمن سباق."
        target_km = float(target_km)
        if target_km <= 0:
                raise ValueError("target must be positive")
        pace = pace_sec_per_km(distance_km, minutes)
        return estimated_time(target_km, pace)


__all__ = [
    "pace_sec_per_km", "pace_display", "speed_kmh",
    "estimated_time", "race_prediction",
]
