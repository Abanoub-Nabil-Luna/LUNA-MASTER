"""luna_eye_rest_2020 — قاعدة 20-20-20.

حساب فترات راحة العين. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

REST_EVERY_MIN = 20
REST_SECONDS = 20
LOOK_FEET = 20


def rest_due(minutes_worked):
        "هل حان وقت الراحة؟"
        minutes_worked = float(minutes_worked)
        if minutes_worked < 0:
                raise ValueError("negative minutes")
        return minutes_worked > 0 and int(minutes_worked) % REST_EVERY_MIN == 0


def rests_in(minutes_worked):
        "عدد مرات الراحة."
        minutes_worked = float(minutes_worked)
        if minutes_worked < 0:
                raise ValueError("negative minutes")
        return int(minutes_worked // REST_EVERY_MIN)


def rest_seconds():
        "ثواني الراحة."
        return REST_SECONDS


def look_distance_meters():
        "مسافة النظر بالمتر."
        return round(LOOK_FEET * 0.3048, 2)


def daily_rest_summary(work_minutes):
        "ملخص راحة العين اليومية."
        work_minutes = float(work_minutes)
        if work_minutes < 0:
                raise ValueError("negative minutes")
        rests = rests_in(work_minutes)
        return {
            "rests": rests,
            "rest_minutes": round(rests * REST_SECONDS / 60.0, 2),
            "distance_m": look_distance_meters(),
        }


__all__ = [
    "REST_EVERY_MIN", "REST_SECONDS", "LOOK_FEET",
    "rest_due", "rests_in", "rest_seconds",
    "look_distance_meters", "daily_rest_summary",
]
