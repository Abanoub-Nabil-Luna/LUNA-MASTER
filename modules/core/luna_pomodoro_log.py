"""luna_pomodoro_log — سجل البومودورو.

تتبع جلسات البومودورو والفواصل. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

WORK_MIN = 25
SHORT_BREAK = 5
LONG_BREAK = 15
LONG_EVERY = 4


def session_breaks(pomodoros):
        "الفواصل المطلوبة."
        pomodoros = int(pomodoros)
        if pomodoros < 0:
                raise ValueError("negative pomodoros")
        short = pomodoros - pomodoros // LONG_EVERY
        return {"short": short, "long": pomodoros // LONG_EVERY}


def total_minutes(pomodoros):
        "الدقائق الكلية شاملة الفواصل."
        pomodoros = int(pomodoros)
        if pomodoros < 0:
                raise ValueError("negative pomodoros")
        work = pomodoros * WORK_MIN
        breaks = session_breaks(pomodoros)
        rest = breaks["short"] * SHORT_BREAK + breaks["long"] * LONG_BREAK
        return work + rest


def focus_ratio(pomodoros):
        "نسبة وقت التركيز."
        pomodoros = int(pomodoros)
        if pomodoros <= 0:
                raise ValueError("pomodoros must be positive")
        work = pomodoros * WORK_MIN
        total = total_minutes(pomodoros)
        return round(work / total * 100.0, 1)


def daily_goal_check(pomodoros, target=8):
        "هل تحقق هدف اليوم؟"
        pomodoros = int(pomodoros)
        target = int(target)
        if pomodoros < 0 or target <= 0:
                raise ValueError("bad input")
        return pomodoros >= target


def week_summary(daily_pomodoros):
        "ملخص أسبوعي."
        if not isinstance(daily_pomodoros, list) or not daily_pomodoros:
                raise ValueError("daily_pomodoros must be non-empty list")
        total = sum(daily_pomodoros)
        return {
            "total": total,
            "average": round(total / len(daily_pomodoros), 1),
            "minutes": total * WORK_MIN,
        }


__all__ = [
    "WORK_MIN", "SHORT_BREAK", "LONG_BREAK", "LONG_EVERY",
    "session_breaks", "total_minutes", "focus_ratio",
    "daily_goal_check", "week_summary",
]
