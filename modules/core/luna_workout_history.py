"""luna_workout_history — تاريخ التمارين.

استخراج إحصاءات من سلسلة جلسات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def streak_days(dates):
        "أطول سلسلة أيام متتالية (تواريخ ISO مرتبة أو لا)."
        if not dates:
                return 0
        from datetime import date
        unique = sorted(set(date.fromisoformat(str(day)) for day in dates))
        best = 1
        current = 1
        for i in range(1, len(unique)):
                if (unique[i] - unique[i - 1]).days == 1:
                        current += 1
                        best = max(best, current)
                else:
                        current = 1
        return best


def weekly_frequency(dates):
        "عدد الجلسات لكل أسبوع ISO مُرمّز بـ (سنة, أسبوع)."
        from datetime import date
        counts = {}
        for day in dates:
                d = date.fromisoformat(str(day))
                year, week, _dow = d.isocalendar()
                key = (year, week)
                counts[key] = counts.get(key, 0) + 1
        return counts


def most_frequent(dates):
        "اليوم الأكثر تكرارًا في الأسبوع (0=اثنين)."
        if not dates:
                return None
        from datetime import date
        counts = {}
        for day in dates:
                d = date.fromisoformat(str(day))
                dow = d.weekday()
                counts[dow] = counts.get(dow, 0) + 1
        return max(counts, key=lambda dow: (counts[dow], -dow))


def gap_days(dates):
        "أكبر فجوة بين جلسات متتالية."
        if not dates:
                return None
        from datetime import date
        unique = sorted(set(date.fromisoformat(str(day)) for day in dates))
        if len(unique) == 1:
                return 0
        biggest = 0
        for i in range(1, len(unique)):
                biggest = max(biggest, (unique[i] - unique[i - 1]).days)
        return biggest


__all__ = ["streak_days", "weekly_frequency", "most_frequent", "gap_days"]
