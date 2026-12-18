"""luna_stretch_desk — إطالات المكتب.

إطالات خفيفة أثناء العمل المكتبي. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

STRETCHES = {
    "neck": 30,
    "shoulders": 30,
    "wrists": 20,
    "back": 40,
}


def total_seconds():
        "زمن الروتين كاملًا."
        return sum(STRETCHES.values())


def routine_minutes(rounds=1):
        "دقائق الروتين."
        rounds = int(rounds)
        if rounds <= 0:
                raise ValueError("rounds must be positive")
        return round(total_seconds() * rounds / 60.0, 2)


def breaks_needed(work_minutes, every=60):
        "عدد فترات الراحة."
        work_minutes = float(work_minutes)
        every = int(every)
        if work_minutes < 0 or every <= 0:
                raise ValueError("bad input")
        return int(work_minutes // every)


def daily_plan(work_minutes, rounds=2):
        "خطة الإطالة اليومية."
        work_minutes = float(work_minutes)
        if work_minutes < 0:
                raise ValueError("negative minutes")
        rounds = int(rounds)
        if rounds <= 0:
                raise ValueError("rounds must be positive")
        return {
            "breaks": breaks_needed(work_minutes),
            "stretch_minutes": routine_minutes(rounds),
        }


def weakest_area(history):
        "المنطقة الأقل إطالة."
        if not isinstance(history, dict) or not history:
                raise ValueError("history must be non-empty dict")
        return min(history.items(), key=lambda pair: (pair[1], pair[0]))[0]


__all__ = [
    "STRETCHES", "total_seconds", "routine_minutes",
    "breaks_needed", "daily_plan", "weakest_area",
]
