"""luna_sleep_hygiene — نظافة النوم.

تقييم عادات النوم وحساب أوقات النوم. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

RECOMMENDED_HOURS = (7.0, 9.0)
SLEEP_CYCLE_MIN = 90


def hours_ok(hours):
        "هل ساعات النوم ضمن المدى الموصى به؟"
        hours = float(hours)
        if hours < 0:
                raise ValueError("negative hours")
        return RECOMMENDED_HOURS[0] <= hours <= RECOMMENDED_HOURS[1]


def cycles_in(hours):
        "عدد دورات النوم."
        hours = float(hours)
        if hours <= 0:
                raise ValueError("hours must be positive")
        return round(hours * 60 / SLEEP_CYCLE_MIN, 1)


def bedtime_for(wake_hour, hours):
        "ساعة النوم للحصول على المدة المطلوبة."
        wake_hour = float(wake_hour)
        hours = float(hours)
        if hours <= 0:
                raise ValueError("hours must be positive")
        if not 0 <= wake_hour < 24:
                raise ValueError("wake hour must be 0..24")
        bedtime = (wake_hour - hours) % 24
        return round(bedtime, 2)


def sleep_quality_score(hours, interruptions):
        "درجة جودة النوم من 100."
        hours = float(hours)
        interruptions = int(interruptions)
        if hours < 0 or interruptions < 0:
                raise ValueError("negative input")
        if hours == 0:
                return 0.0
        ideal = sum(RECOMMENDED_HOURS) / 2
        base = 100.0 * min(hours / ideal, 1.0)
        penalty = interruptions * 5.0
        return round(max(base - penalty, 0.0), 1)


def wake_summary(wake_hour, hours, interruptions=0):
        "ملخص ليلة نوم."
        return {
            "bedtime": bedtime_for(wake_hour, hours),
            "cycles": cycles_in(hours),
            "quality": sleep_quality_score(hours, interruptions),
        }


__all__ = [
    "RECOMMENDED_HOURS", "SLEEP_CYCLE_MIN", "hours_ok",
    "cycles_in", "bedtime_for", "sleep_quality_score", "wake_summary",
]
