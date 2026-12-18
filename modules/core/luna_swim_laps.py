"""luna_swim_laps — حسابات السباحة.

أشواط ومسافات حوض. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

POOL_LENGTHS = {"25m": 25, "50m": 50, "33m": 33, "25yd": 22.86}


def pool_length(pool):
        "طول الحوض بالمتر."
        if pool not in POOL_LENGTHS:
                raise KeyError("unknown pool")
        return POOL_LENGTHS[pool]


def laps_distance(laps, pool):
        "مسافة الأشواط بالمتر."
        laps = int(laps)
        if laps < 0:
                raise ValueError("negative laps")
        return round(laps * pool_length(pool), 1)


def laps_for_distance(distance_m, pool):
        "عدد الأشواط المطلوبة (تقريب لأعلى شوط)."
        distance_m = float(distance_m)
        if distance_m <= 0:
                raise ValueError("distance must be positive")
        length = pool_length(pool)
        return int(-(-distance_m // length))


def pace_per_100(distance_m, seconds):
        "إيقاع كل 100 متر."
        distance_m = float(distance_m)
        seconds = float(seconds)
        if distance_m <= 0 or seconds < 0:
                raise ValueError("invalid values")
        return round(seconds / distance_m * 100, 1)


def split_session(laps, parts):
        "توزيع الأشواط على أجزاء الجلسة."
        laps = int(laps)
        parts = int(parts)
        if parts <= 0:
                raise ValueError("parts must be positive")
        if laps < 0:
                raise ValueError("negative laps")
        base, rem = divmod(laps, parts)
        return [base + 1 if i < rem else base for i in range(parts)]


__all__ = [
    "POOL_LENGTHS", "pool_length", "laps_distance",
    "laps_for_distance", "pace_per_100", "split_session",
]
