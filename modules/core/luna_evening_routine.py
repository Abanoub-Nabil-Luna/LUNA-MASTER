"""luna_evening_routine — روتين المساء.

خطوات المساء قبل النوم. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

STEPS = ("tidy_up", "prepare_clothes", "skincare", "read", "plan_tomorrow")


def routine_score(done):
        "درجة إتمام الروتين."
        if not isinstance(done, (list, tuple, set)):
                raise TypeError("done must be a list")
        kept = sum(1 for step in done if step in STEPS)
        return int(round(kept / len(STEPS) * 100))


def total_minutes(done, minutes_per_step=8):
        "زمن الروتين المنجز."
        if not isinstance(done, (list, tuple, set)):
                raise TypeError("done must be a list")
        minutes_per_step = float(minutes_per_step)
        if minutes_per_step <= 0:
                raise ValueError("minutes must be positive")
        kept = sum(1 for step in done if step in STEPS)
        return int(round(kept * minutes_per_step))


def next_step(done):
        "الخطوة القادمة غير المنجزة أو None."
        if not isinstance(done, (list, tuple, set)):
                raise TypeError("done must be a list")
        for step in STEPS:
                if step not in done:
                        return step
        return None


def rush_flag(minutes_left, done, minutes_per_step=8):
        "هل الوقت ضيق؟"
        minutes_left = float(minutes_left)
        if not isinstance(done, (list, tuple, set)):
                raise TypeError("done must be a list")
        minutes_per_step = float(minutes_per_step)
        if minutes_per_step <= 0:
                raise ValueError("minutes must be positive")
        remaining_steps = sum(1 for step in STEPS if step not in done)
        return remaining_steps * minutes_per_step > minutes_left


def streak_log(dates):
        "أطول سلسلة التزام بالروتين."
        if not dates:
                return 0
        from datetime import date
        unique = sorted(set(date.fromisoformat(str(day)) for day in dates))
        best = 1
        current = 1
        for i in range(1, len(unique)):
                if (unique[i] - unique[i - 1]).days == 1:
                        current += 1
                        best = max(best, current)
                else:
                        current = 1
        return best


__all__ = [
    "STEPS", "routine_score", "total_minutes",
    "next_step", "rush_flag", "streak_log",
]
