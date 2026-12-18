"""luna_workout_plan — خطة التمرين.

بناء خطة تمرين أسبوعية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

SPLITS = {
    "full_body": 3,
    "upper_lower": 4,
    "push_pull_legs": 6,
}


def days_per_week(split):
        "أيام التمرين الأسبوعية."
        if split not in SPLITS:
                raise KeyError("unknown split")
        return SPLITS[split]


def rest_days(split):
        "أيام الراحة."
        return 7 - days_per_week(split)


def weekly_volume(split, sets_per_session):
        "المجموعات الأسبوعية."
        sets_per_session = int(sets_per_session)
        if sets_per_session <= 0:
                raise ValueError("sets must be positive")
        return days_per_week(split) * sets_per_session


def session_minutes(sets, rest_sec=90, work_sec=45):
        "دقائق الجلسة."
        sets = int(sets)
        rest_sec = int(rest_sec)
        work_sec = int(work_sec)
        if sets <= 0 or rest_sec < 0 or work_sec < 0:
                raise ValueError("bad input")
        return round(sets * (rest_sec + work_sec) / 60.0, 1)


def weekly_minutes(split, sets_per_session):
        "دقائق الأسبوع."
        sessions = days_per_week(split)
        return round(session_minutes(sets_per_session) * sessions, 1)


__all__ = [
    "SPLITS", "days_per_week", "rest_days",
    "weekly_volume", "session_minutes", "weekly_minutes",
]
