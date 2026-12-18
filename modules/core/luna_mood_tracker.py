"""luna_mood_tracker — متتبع المزاج.

تسجيل المزاج اليومي وتحليله. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

MOOD_SCALE = (1, 5)


def valid_mood(value):
        "هل القيمة ضمن المقياس؟"
        value = int(value)
        return MOOD_SCALE[0] <= value <= MOOD_SCALE[1]


def average_mood(values):
        "متوسط المزاج."
        if not isinstance(values, list) or not values:
                raise ValueError("values must be non-empty list")
        for v in values:
                if not valid_mood(v):
                        raise ValueError("mood out of scale")
        return round(sum(values) / len(values), 2)


def mood_label(value):
        "تسمية المزاج."
        if not valid_mood(value):
                raise ValueError("mood out of scale")
        labels = {1: "low", 2: "down", 3: "neutral", 4: "good", 5: "great"}
        return labels[int(value)]


def trend(values):
        "اتجاه المزاج."
        if not isinstance(values, list) or len(values) < 2:
                raise ValueError("need at least two values")
        for v in values:
                if not valid_mood(v):
                        raise ValueError("mood out of scale")
        first, last = values[0], values[-1]
        if last > first:
                return "up"
        if last < first:
                return "down"
        return "flat"


def best_streak(values, mood=4):
        "أطول سلسلة مزاج جيد."
        if not isinstance(values, list):
                raise ValueError("values must be a list")
        if not valid_mood(mood):
                raise ValueError("mood out of scale")
        best = 0
        current = 0
        for v in values:
                if v >= mood:
                        current += 1
                        best = max(best, current)
                else:
                        current = 0
        return best


__all__ = [
    "MOOD_SCALE", "valid_mood", "average_mood",
    "mood_label", "trend", "best_streak",
]
