"""luna_breathing_478 — تنفس 4-7-8.

حساب أزمنة جلسات التنفس المتعمق. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

INHALE_SEC = 4
HOLD_SEC = 7
EXHALE_SEC = 8


def cycle_seconds():
        "زمن الدورة الواحدة بالثواني."
        return INHALE_SEC + HOLD_SEC + EXHALE_SEC


def session_seconds(cycles):
        "زمن الجلسة كاملة."
        cycles = int(cycles)
        if cycles <= 0:
                raise ValueError("cycles must be positive")
        return cycles * cycle_seconds()


def daily_recommended_cycles():
        "الدورات الموصى بها يوميًا."
        return 4


def calm_score(cycles_done):
        "درجة الهدوء التقديرية."
        cycles_done = int(cycles_done)
        if cycles_done < 0:
                raise ValueError("negative cycles")
        target = daily_recommended_cycles()
        return round(min(cycles_done / target * 100.0, 100.0), 1)


def schedule_weekly_minutes(days):
        "دقائق التنفس الأسبوعية."
        days = int(days)
        if days <= 0:
                raise ValueError("days must be positive")
        minutes = session_seconds(daily_recommended_cycles()) / 60.0
        return round(minutes * days, 1)


__all__ = [
    "INHALE_SEC", "HOLD_SEC", "EXHALE_SEC",
    "cycle_seconds", "session_seconds", "daily_recommended_cycles",
    "calm_score", "schedule_weekly_minutes",
]
