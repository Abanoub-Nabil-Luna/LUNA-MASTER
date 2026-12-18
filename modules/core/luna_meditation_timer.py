"""luna_meditation_timer — مؤقت التأمل.

جلسات وأنفاس موجّهة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def breathing_pattern(pattern_name):
        "نمط تنفس بالثواني (شهيق، حبس، زفير)."
        patterns = {
            "box": (4, 4, 4, 4),
            "478": (4, 7, 8, 0),
            "calm": (4, 0, 6, 0),
        }
        if pattern_name not in patterns:
                raise KeyError("unknown pattern")
        return patterns[pattern_name]


def cycle_seconds(pattern_name):
        "طول دورة تنفس بالثواني."
        return sum(breathing_pattern(pattern_name))


def breaths_in_session(minutes, pattern_name):
        "عدد دورات التنفس في الجلسة."
        minutes = float(minutes)
        if minutes < 0:
                raise ValueError("negative minutes")
        cycle = cycle_seconds(pattern_name)
        if cycle == 0:
                raise ValueError("zero cycle")
        return int((minutes * 60) // cycle)


def session_streak(log):
        "أطول سلسلة أيام متتالية في سجل الجلسات (ISO)."
        if not log:
                return 0
        from datetime import date
        unique = sorted(set(date.fromisoformat(str(day)) for day in log))
        best = 1
        current = 1
        for i in range(1, len(unique)):
                if (unique[i] - unique[i - 1]).days == 1:
                        current += 1
                        best = max(best, current)
                else:
                        current = 1
        return best


def weekly_minutes(log):
        "مجموع دقائق الأسبوع من السجل [(يوم, دقائق), ...]."
        return round(sum(float(minutes) for _day, minutes in log), 1)


__all__ = [
    "breathing_pattern", "cycle_seconds", "breaths_in_session",
    "session_streak", "weekly_minutes",
]
