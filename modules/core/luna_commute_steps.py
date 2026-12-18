"""luna_commute_steps — خطوات المواصلات.

خطوات المشي اليومية من التنقل. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

STEPS_PER_KM = 1350.0


def walk_steps(distance_km):
        "خطوات مسافة مشي."
        distance_km = float(distance_km)
        if distance_km < 0:
                raise ValueError("negative distance")
        return int(round(distance_km * STEPS_PER_KM))


def commute_legs(legs):
        "مجموع خطوات رحلة [(وسيلة, دقائق), ...]."
        rates = {"walk": 90.0, "bus_walk": 40.0, "metro_walk": 35.0, "car_walk": 15.0}
        total = 0
        for mode, minutes in legs:
                if mode not in rates:
                        raise KeyError("unknown mode")
                minutes = float(minutes)
                if minutes < 0:
                        raise ValueError("negative minutes")
                total += rates[mode] * minutes
        return int(round(total))


def daily_commute_goal(morning, evening, goal=4000):
        "نسبة تحقيق هدف خطوات التنقل."
        total = morning + evening
        if morning < 0 or evening < 0 or goal <= 0:
                raise ValueError("invalid values")
        return int(round(min(total / goal * 100, 100.0)))


def stairs_bonus(floors):
        "خطوات صعود الدرج (20 خطوة/طابق)."
        floors = int(floors)
        if floors < 0:
                raise ValueError("negative floors")
        return floors * 20


def park_and_walk(drive_minutes, walk_minutes):
        "خطوات خيار الوقوف بعيدًا ثم المشي."
        drive_minutes = float(drive_minutes)
        walk_minutes = float(walk_minutes)
        if drive_minutes < 0 or walk_minutes < 0:
                raise ValueError("negative minutes")
        return int(round(walk_minutes * 90))


__all__ = [
    "STEPS_PER_KM", "walk_steps", "commute_legs",
    "daily_commute_goal", "stairs_bonus", "park_and_walk",
]
