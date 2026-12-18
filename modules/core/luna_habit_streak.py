"""luna_habit_streak — سلسلة العادات.

تتبع سلاسل الالتزام بالعادات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def current_streak(flags):
        "السلسلة الحالية من النهاية."
        if not isinstance(flags, list):
                raise ValueError("flags must be a list")
        streak = 0
        for flag in reversed(flags):
                if flag:
                        streak += 1
                else:
                        break
        return streak


def longest_streak(flags):
        "أطول سلسلة."
        if not isinstance(flags, list):
                raise ValueError("flags must be a list")
        best = 0
        current = 0
        for flag in flags:
                if flag:
                        current += 1
                        best = max(best, current)
                else:
                        current = 0
        return best


def completion_pct(flags):
        "نسبة الإنجاز."
        if not isinstance(flags, list) or not flags:
                raise ValueError("flags must be non-empty list")
        done = sum(1 for flag in flags if flag)
        return round(done / len(flags) * 100.0, 1)


def streak_report(flags):
        "تقرير السلسلة."
        return {
            "current": current_streak(flags),
            "longest": longest_streak(flags),
            "completion": completion_pct(flags),
        }


def milestone_for(streak):
        "المعلم الحالي."
        streak = int(streak)
        if streak < 0:
                raise ValueError("negative streak")
        milestones = [3, 7, 14, 30, 60, 100]
        reached = [m for m in milestones if streak >= m]
        return reached[-1] if reached else 0


__all__ = [
    "current_streak", "longest_streak", "completion_pct",
    "streak_report", "milestone_for",
]
