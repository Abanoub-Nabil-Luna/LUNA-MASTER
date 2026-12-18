"""luna_coffee_manners — آداب القهوة.

توقيت القهوة وكمياتها. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

CUP_MG = 95.0
MAX_DAILY = 400.0


def cups_safe(cups):
        "هل عدد الأكواب آمن؟"
        cups = int(cups)
        if cups < 0:
                raise ValueError("negative cups")
        return cups * CUP_MG <= MAX_DAILY


def caffeine_after_cups(cups):
        "الكافيين بعد الأكواب."
        cups = int(cups)
        if cups < 0:
                raise ValueError("negative cups")
        return round(cups * CUP_MG, 1)


def last_safe_cup(bed_hour, buffer_hours=6):
        "آخر كوب آمن."
        bed_hour = int(bed_hour)
        buffer_hours = int(buffer_hours)
        if not 0 <= bed_hour < 24 or buffer_hours < 0:
                raise ValueError("bad input")
        return (bed_hour - buffer_hours) % 24


def morning_only(cups, last_cup_hour):
        "هل القهوة صباحية فقط؟"
        cups = int(cups)
        last_cup_hour = int(last_cup_hour)
        if cups < 0 or not 0 <= last_cup_hour < 24:
                raise ValueError("bad input")
        return last_cup_hour <= 12 and cups_safe(cups)


def weekly_caffeine(cups_per_day):
        "كافيين الأسبوع."
        if not isinstance(cups_per_day, list) or not cups_per_day:
                raise ValueError("cups_per_day must be non-empty list")
        total = sum(int(c) for c in cups_per_day) * CUP_MG
        return round(total, 1)


__all__ = [
    "CUP_MG", "MAX_DAILY", "cups_safe",
    "caffeine_after_cups", "last_safe_cup", "morning_only", "weekly_caffeine",
]
