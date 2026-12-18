"""luna_evening_winddown — استرخاء المساء.

روتين تهدئة ما قبل النوم. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

STEPS = {
    "screens_off": 60,
    "dim_lights": 10,
    "reading": 20,
    "breathing": 10,
}


def total_minutes():
        "زمن الروتين كاملًا."
        return sum(STEPS.values())


def start_before(bedtime_hour):
        "ساعة البدء قبل النوم."
        bedtime_hour = float(bedtime_hour)
        if not 0 <= bedtime_hour < 24:
                raise ValueError("bedtime must be 0..24")
        return round((bedtime_hour - total_minutes() / 60.0) % 24, 2)


def step_order():
        "ترتيب الخطوات من الأطول للأقصر."
        return sorted(STEPS.items(), key=lambda pair: (-pair[1], pair[0]))


def adherence_pct(done_steps):
        "نسبة الالتزام بالروتين."
        if not isinstance(done_steps, list):
                raise ValueError("done_steps must be a list")
        if not done_steps:
                return 0.0
        done = sum(1 for s in done_steps if s in STEPS)
        return round(done / len(done_steps) * 100.0, 1)


def skip_penalty(skipped):
        "عقوبة الخطوات المتخطاة."
        skipped = int(skipped)
        if skipped < 0:
                raise ValueError("negative skipped")
        return round(min(skipped * 10.0, 100.0), 1)


__all__ = [
    "STEPS", "total_minutes", "start_before",
    "step_order", "adherence_pct", "skip_penalty",
]
