"""luna_run_pace — حسابات الجري.

إيقاع وأزمنة سباق. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def pace_seconds_per_km(distance_km, total_seconds):
        "الإيقاع بالثواني لكل كيلومتر."
        distance_km = float(distance_km)
        total_seconds = float(total_seconds)
        if distance_km <= 0 or total_seconds < 0:
                raise ValueError("invalid values")
        return round(total_seconds / distance_km, 1)


def format_pace(sec_per_km):
        "تنسيق الإيقاع mm:ss."
        sec_per_km = int(sec_per_km)
        if sec_per_km < 0:
                raise ValueError("negative pace")
        minutes, seconds = divmod(sec_per_km, 60)
        return "{:02d}:{:02d}".format(minutes, seconds)


def race_time(distance_km, pace_sec_per_km):
        "زمن السباق الكلي بالثواني."
        distance_km = float(distance_km)
        pace_sec_per_km = float(pace_sec_per_km)
        if distance_km <= 0 or pace_sec_per_km < 0:
                raise ValueError("invalid values")
        return round(distance_km * pace_sec_per_km, 1)


def split_times(distance_km, pace_sec_per_km, split_km=1.0):
        "الأزمنة التراكمية عند حدود التقسيم."
        distance_km = float(distance_km)
        pace_sec_per_km = float(pace_sec_per_km)
        split_km = float(split_km)
        if distance_km <= 0 or split_km <= 0 or pace_sec_per_km < 0:
                raise ValueError("invalid values")
        marks = []
        current = split_km
        while current < distance_km:
                marks.append(round(current * pace_sec_per_km, 1))
                current += split_km
        marks.append(round(distance_km * pace_sec_per_km, 1))
        return marks


def speed_kmh(pace_sec_per_km):
        "السرعة بالكيلومتر/ساعة."
        pace_sec_per_km = float(pace_sec_per_km)
        if pace_sec_per_km <= 0:
                raise ValueError("pace must be positive")
        return round(3600 / pace_sec_per_km, 2)


__all__ = [
    "pace_seconds_per_km", "format_pace", "race_time",
    "split_times", "speed_kmh",
]
