"""luna_morning_routine — روتين الصباح.

خطوات بداية اليوم. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

STEPS = ("hydrate", "stretch", "shower", "breakfast", "plan_day")


def routine_score(done):
        "درجة إتمام الروتين الصباحي."
        if not isinstance(done, (list, tuple, set)):
                raise TypeError("done must be a list")
        kept = sum(1 for step in done if step in STEPS)
        return int(round(kept / len(STEPS) * 100))


def time_needed(done, minutes_per_step=10):
        "الوقت المتبقي للخطوات الناقصة."
        if not isinstance(done, (list, tuple, set)):
                raise TypeError("done must be a list")
        minutes_per_step = float(minutes_per_step)
        if minutes_per_step <= 0:
                raise ValueError("minutes must be positive")
        remaining = sum(1 for step in STEPS if step not in done)
        return int(round(remaining * minutes_per_step))


def wake_time_calc(departure_minutes, prep_minutes, buffer_minutes=15):
        "وقت الاستيقاظ المحسوب."
        departure_minutes = float(departure_minutes)
        prep_minutes = float(prep_minutes)
        buffer_minutes = float(buffer_minutes)
        if departure_minutes < 0 or prep_minutes < 0 or buffer_minutes < 0:
                raise ValueError("negative values")
        return int(round((departure_minutes - prep_minutes - buffer_minutes) % 1440))


def rushed_flag(wake_minutes, departure_minutes, prep_minutes):
        "هل الصباح مضغوط؟"
        wake_minutes = float(wake_minutes)
        departure_minutes = float(departure_minutes)
        prep_minutes = float(prep_minutes)
        if min(wake_minutes, departure_minutes, prep_minutes) < 0:
                raise ValueError("negative values")
        available = departure_minutes - wake_minutes
        return prep_minutes > available


def sunlight_minutes(age, season):
        "دقائق ضوء الصباح الموصى بها."
        age = int(age)
        if age <= 0:
                raise ValueError("age must be positive")
        seasons = {"summer": 15, "winter": 25}
        if season not in seasons:
                raise ValueError("unknown season")
        minutes = seasons[season]
        if age >= 65:
                minutes += 5
        return minutes


__all__ = [
    "STEPS", "routine_score", "time_needed",
    "wake_time_calc", "rushed_flag", "sunlight_minutes",
]
