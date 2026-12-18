"""luna_plank_timer — مؤقت البلانك.

جلسات بلانك وتدرّج زمني. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def plank_level(best_seconds):
        "مستوى حسب أفضل زمن."
        best_seconds = int(best_seconds)
        if best_seconds < 0:
                raise ValueError("negative seconds")
        if best_seconds < 30:
                return "beginner"
        if best_seconds < 60:
                return "intermediate"
        if best_seconds < 120:
                return "advanced"
        return "elite"


def session_plan(best_seconds, sets=3):
        "خطة جلسة: 70% من الأفضل لكل مجموعة."
        best_seconds = int(best_seconds)
        sets = int(sets)
        if best_seconds <= 0 or sets <= 0:
                raise ValueError("values must be positive")
        hold = max(10, int(round(best_seconds * 0.7)))
        return [hold] * sets


def progression(best_seconds, weeks):
        "زمن مستهدف بعد أسابيع (+5 ثوانٍ أسبوعيًا)."
        best_seconds = int(best_seconds)
        weeks = int(weeks)
        if best_seconds <= 0 or weeks < 0:
                raise ValueError("invalid values")
        return int(round(best_seconds + weeks * 5))


def rest_between(sets, rest_seconds=45):
        "إجمالي الراحة بين المجموعات."
        sets = int(sets)
        rest_seconds = int(rest_seconds)
        if sets <= 0 or rest_seconds < 0:
                raise ValueError("invalid values")
        return max(sets - 1, 0) * rest_seconds


def total_session(best_seconds, sets=3, rest_seconds=45):
        "زمن الجلسة الكامل (أداء + راحة)."
        plan = session_plan(best_seconds, sets)
        return sum(plan) + rest_between(sets, rest_seconds)


__all__ = [
    "plank_level", "session_plan", "progression",
    "rest_between", "total_session",
]
