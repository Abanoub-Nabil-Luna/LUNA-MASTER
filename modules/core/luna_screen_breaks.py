"""luna_screen_breaks — استراحات الشاشة.

قاعدة 20-20-20 وجدولة الاستراحات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

BREAK_EVERY = 20
LOOK_AWAY_FEET = 20
LOOK_AWAY_SECONDS = 20


def breaks_needed(work_minutes, every=BREAK_EVERY):
        "عدد الاستراحات المطلوبة."
        work_minutes = float(work_minutes)
        every = float(every)
        if work_minutes < 0 or every <= 0:
                raise ValueError("invalid values")
        return int(work_minutes // every)


def next_break_in(minutes_worked, every=BREAK_EVERY):
        "دقائق حتى الاستراحة القادمة."
        minutes_worked = float(minutes_worked)
        every = float(every)
        if minutes_worked < 0 or every <= 0:
                raise ValueError("invalid values")
        return int(round(every - (minutes_worked % every)))


def rule_summary():
        "ملخص القاعدة."
        return {
            "every_minutes": BREAK_EVERY,
            "look_away_feet": LOOK_AWAY_FEET,
            "look_away_seconds": LOOK_AWAY_SECONDS,
        }


def eye_strain_risk(screen_hours, breaks_taken):
        "خطر إجهاد العين."
        screen_hours = float(screen_hours)
        breaks_taken = int(breaks_taken)
        if screen_hours < 0 or breaks_taken < 0:
                raise ValueError("negative values")
        expected = breaks_needed(screen_hours * 60)
        if breaks_taken >= expected:
                return "low"
        if breaks_taken >= expected / 2:
                return "moderate"
        return "high"


def daily_break_minutes(work_hours):
        "دقائق الاستراحة اليومية."
        work_hours = float(work_hours)
        if work_hours < 0:
                raise ValueError("negative hours")
        breaks = breaks_needed(work_hours * 60)
        return int(round(breaks * LOOK_AWAY_SECONDS / 60))


__all__ = [
    "BREAK_EVERY", "LOOK_AWAY_FEET", "LOOK_AWAY_SECONDS",
    "breaks_needed", "next_break_in", "rule_summary",
    "eye_strain_risk", "daily_break_minutes",
]
