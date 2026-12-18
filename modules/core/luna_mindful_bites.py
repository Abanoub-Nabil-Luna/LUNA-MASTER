"""luna_mindful_bites — الأكل الواعي.

تتبع سرعة الأكل ولقم العشاء. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

DEFAULT_CHEW_TARGET = 20


def pace_rating(minutes, bites):
        "تقييم سرعة الأكل."
        minutes = float(minutes)
        bites = int(bites)
        if minutes < 0 or bites < 0:
                raise ValueError("negative input")
        if bites == 0:
                return "no_food"
        per_bite = minutes / bites
        if per_bite >= 0.5:
                return "slow"
        if per_bite >= 0.25:
                return "balanced"
        return "rushed"


def chew_score(chews, target=DEFAULT_CHEW_TARGET):
        "نسبة مضغ اللفمة."
        chews = int(chews)
        target = int(target)
        if chews < 0 or target <= 0:
                raise ValueError("bad input")
        return round(min(chews / target * 100.0, 100.0), 1)


def pauses_needed(minutes, pause_every=5):
        "عدد التوقفات الموصى بها."
        minutes = float(minutes)
        pause_every = int(pause_every)
        if minutes < 0 or pause_every <= 0:
                raise ValueError("bad input")
        return int(minutes // pause_every)


def water_sips(minutes):
        "جرعات ماء موصى بها أثناء الوجبة."
        minutes = float(minutes)
        if minutes < 0:
                raise ValueError("negative minutes")
        return max(int(minutes // 10), 0)


def session_summary(minutes, bites, chews):
        "ملخص جلسة الأكل."
        return {
            "pace": pace_rating(minutes, bites),
            "chew_pct": chew_score(chews),
            "pauses": pauses_needed(minutes),
        }


__all__ = [
    "DEFAULT_CHEW_TARGET", "pace_rating", "chew_score",
    "pauses_needed", "water_sips", "session_summary",
]
