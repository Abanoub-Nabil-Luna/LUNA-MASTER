"""luna_habit_streak — سلسلة العادة.

تتبع أيام العادة المتتالية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def current_streak(done_flags):
        "السلسلة الحالية (تُحسب من النهاية)."
        streak = 0
        for flag in reversed(list(done_flags)):
                if flag:
                        streak += 1
                else:
                        break
        return streak


def longest_streak(done_flags):
        "أطول سلسلة تاريخية."
        longest = current = 0
        for flag in done_flags:
                if flag:
                        current += 1
                        longest = max(longest, current)
                else:
                        current = 0
        return longest


def completion_rate(done_flags):
        "نسبة أيام الإنجاز."
        flags = list(done_flags)
        if not flags:
                return 0.0
        return round(sum(1 for flag in flags if flag) * 100 / len(flags), 2)


def streak_at_risk(done_flags, grace_days=0):
        "هل السلسلة معرضة للكسر؟"
        grace_days = int(grace_days)
        if grace_days < 0:
                raise ValueError("negative grace")
        streak = current_streak(done_flags)
        return streak > 0 and streak <= grace_days


def milestone_next(done_flags, milestones=(7, 21, 30, 100)):
        "المحطة القادمة بعد السلسلة الحالية."
        streak = current_streak(done_flags)
        for milestone in milestones:
                if streak < milestone:
                        return milestone
        return None


__all__ = [
        "current_streak", "longest_streak", "completion_rate",
        "streak_at_risk", "milestone_next",
]
