"""luna_step_counter — عداد الخطوات.

تحليل الخطوات اليومية والأسبوعية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

DAILY_GOAL = 8000
KM_PER_STEP = 0.00076


def steps_km(steps):
        "تحويل الخطوات إلى كيلومترات."
        steps = int(steps)
        if steps < 0:
                raise ValueError("negative steps")
        return round(steps * KM_PER_STEP, 2)


def goal_pct(steps):
        "نسبة تحقيق الهدف."
        steps = int(steps)
        if steps < 0:
                raise ValueError("negative steps")
        return round(min(steps / DAILY_GOAL * 100.0, 100.0), 1)


def weekly_average(week_steps):
        "متوسط الأسبوع."
        if not isinstance(week_steps, list) or not week_steps:
                raise ValueError("week_steps must be non-empty list")
        return round(sum(week_steps) / len(week_steps), 0)


def best_day(week_steps, days=None):
        "أفضل يوم خطوات."
        if not isinstance(week_steps, list) or not week_steps:
                raise ValueError("week_steps must be non-empty list")
        days = days or ["sat", "sun", "mon", "tue", "wed", "thu", "fri"]
        if len(days) != len(week_steps):
                raise ValueError("days length mismatch")
        best = max(range(len(week_steps)), key=lambda i: week_steps[i])
        return days[best]


def streak_days(daily_steps):
        "أيام تحقيق الهدف المتتالية."
        if not isinstance(daily_steps, list):
                raise ValueError("daily_steps must be a list")
        streak = 0
        for steps in reversed(daily_steps):
                if steps >= DAILY_GOAL:
                        streak += 1
                else:
                        break
        return streak


__all__ = [
    "DAILY_GOAL", "KM_PER_STEP", "steps_km",
    "goal_pct", "weekly_average", "best_day", "streak_days",
]
