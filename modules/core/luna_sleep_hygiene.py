"""luna_sleep_hygiene — نظافة النوم.

عادات نوم صحية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

HABITS = (
    "consistent_schedule",
    "dark_room",
    "cool_room",
    "no_caffeine_late",
    "no_screens_before",
)


def hygiene_score(habits):
        "درجة نظافة النوم من 100."
        if not isinstance(habits, (list, tuple, set)):
                raise TypeError("habits must be a list")
        kept = sum(1 for habit in habits if habit in HABITS)
        return int(round(kept / len(HABITS) * 100))


def caffeine_cutoff_hour(bedtime_hour):
        "ساعة قطع الكافيين (6 ساعات قبل النوم)."
        bedtime_hour = float(bedtime_hour)
        if not 0 <= bedtime_hour <= 24:
                raise ValueError("hour out of range")
        return int(round((bedtime_hour - 6) % 24))


def wind_down_minutes(age):
        "دقائق التهدئة قبل النوم."
        age = int(age)
        if age <= 0:
                raise ValueError("age must be positive")
        return 30 if age >= 18 else 45


def bedroom_recommendations(score):
        "توصيات الغرفة."
        score = int(score)
        if not 0 <= score <= 100:
                raise ValueError("score out of range")
        tips = []
        if score < 100:
            tips.append("dark_room")
        if score < 80:
            tips.append("cool_room")
        return tips


def consistency(week_bedtimes):
        "ثبات مواعيد النوم (مدى التباين بالساعات)."
        if len(week_bedtimes) < 2:
                raise ValueError("need at least 2 bedtimes")
        values = [float(value) % 24 for value in week_bedtimes]
        return round(max(values) - min(values), 2)


__all__ = [
    "HABITS", "hygiene_score", "caffeine_cutoff_hour",
    "wind_down_minutes", "bedroom_recommendations", "consistency",
]
