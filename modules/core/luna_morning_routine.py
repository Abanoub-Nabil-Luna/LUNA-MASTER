"""luna_morning_routine — روتين الصباح.

بناء وتقييم روتين الصباح. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

STEPS = {
    "hydrate": 5,
    "stretch": 10,
    "shower": 15,
    "breakfast": 20,
}


def total_minutes():
        "زمن الروتين كاملًا."
        return sum(STEPS.values())


def wake_time(commit_hour, minutes_before):
        "وقت الاستيقاظ قبل الالتزام."
        commit_hour = float(commit_hour)
        minutes_before = int(minutes_before)
        if minutes_before < 0:
                raise ValueError("negative minutes")
        if not 0 <= commit_hour < 24:
                raise ValueError("commit hour must be 0..24")
        wake = (commit_hour * 60 - minutes_before) % (24 * 60)
        return round(wake / 60.0, 2)


def routine_score(done_steps):
        "درجة الالتزام بالروتين."
        if not isinstance(done_steps, list):
                raise ValueError("done_steps must be a list")
        if not done_steps:
                return 0.0
        done = sum(1 for s in done_steps if s in STEPS)
        return round(done / len(STEPS) * 100.0, 1)


def fastest_plan(skip):
        "أقصر روتين مع تخطي خطوات."
        if not isinstance(skip, list):
                raise ValueError("skip must be a list")
        total = 0
        for step, minutes in STEPS.items():
                if step not in skip:
                        total += minutes
        return total


def consistency_pct(week_flags):
        "نسبة الالتزام الأسبوعية."
        if not isinstance(week_flags, list) or not week_flags:
                raise ValueError("week_flags must be non-empty list")
        good = sum(1 for score in week_flags if float(score) >= 75.0)
        return round(good / len(week_flags) * 100.0, 1)


__all__ = [
    "STEPS", "total_minutes", "wake_time",
    "routine_score", "fastest_plan", "consistency_pct",
]
