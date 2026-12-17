"""luna_focus_session — جلسة تركيز.

تتبع جلسات التركيز اليومية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


class FocusTracker:
        "يتتبع جلسات التركيز."

        def __init__(self, daily_target_minutes=120):
                daily_target_minutes = int(daily_target_minutes)
                if daily_target_minutes <= 0:
                        raise ValueError("target must be positive")
                self.daily_target = daily_target_minutes
                self.sessions = []

        def log_session(self, minutes):
                "يسجل جلسة."
                minutes = int(minutes)
                if minutes <= 0:
                        raise ValueError("session must be positive")
                self.sessions.append(minutes)

        def total_today(self):
                "مجموع دقائق اليوم."
                return sum(self.sessions)

        def target_progress(self):
                "نسبة تحقق الهدف."
                return round(self.total_today() * 100 / self.daily_target, 2)

        def target_met(self):
                "هل تحقق الهدف؟"
                return self.total_today() >= self.daily_target

        def longest_session(self):
                "أطول جلسة."
                return max(self.sessions) if self.sessions else 0


def streak_days(daily_minutes, threshold):
        "أطول تتابع أيام فوق العتبة."
        threshold = int(threshold)
        if threshold < 0:
                raise ValueError("negative threshold")
        longest = current = 0
        for minutes in daily_minutes:
                if minutes >= threshold:
                        current += 1
                        longest = max(longest, current)
                else:
                        current = 0
        return longest


def weekly_summary(daily_minutes):
        "ملخص أسبوعي."
        if not daily_minutes:
                return {"total": 0, "average": 0.0, "days": 0}
        return {
                "total": sum(daily_minutes),
                "average": round(sum(daily_minutes) / len(daily_minutes), 2),
                "days": len(daily_minutes),
        }


__all__ = ["FocusTracker", "streak_days", "weekly_summary"]
