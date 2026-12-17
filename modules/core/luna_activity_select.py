"""luna_activity_select — اختيار الفعاليات.

جدولة جشعة بأوقات النهاية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def select_max_activities(activities):
        "أكبر مجموعة فعاليات غير متداخلة (بداية، نهاية)."
        activities = [(int(s), int(e)) for s, e in activities]
        if any(s > e for s, e in activities):
                raise ValueError("bad interval")
        ordered = sorted(activities, key=lambda a: a[1])
        chosen = []
        last_end = float("-inf")
        for start, end in ordered:
                if start >= last_end:
                        chosen.append((start, end))
                        last_end = end
        return chosen


def max_activities_count(activities):
        "عدد أكبر مجموعة فعاليات."
        return len(select_max_activities(activities))


def meeting_rooms_needed(activities):
        "أقل عدد قاعات للفعاليات كلها."
        events = []
        for start, end in activities:
                events.append((int(start), 1))
                events.append((int(end), -1))
        events.sort(key=lambda e: (e[0], e[1]))
        current = 0
        peak = 0
        for _, delta in events:
                current += delta
                peak = max(peak, current)
        return peak


def min_platforms(arrivals, departures):
        "أقل منصات قطارات من أوقات وصول ومغادرة."
        arrivals = sorted(int(a) for a in arrivals)
        departures = sorted(int(d) for d in departures)
        platforms = 0
        peak = 0
        i = 0
        j = 0
        while i < len(arrivals):
                if arrivals[i] <= departures[j]:
                        platforms += 1
                        i += 1
                        peak = max(peak, platforms)
                else:
                        platforms -= 1
                        j += 1
        return peak


def can_attend_all(activities):
        "هل يمكن حضور الكل بلا تداخل؟"
        ordered = sorted((int(s), int(e)) for s, e in activities)
        for i in range(1, len(ordered)):
                if ordered[i][0] < ordered[i - 1][1]:
                        return False
        return True


__all__ = [
        "select_max_activities", "max_activities_count",
        "meeting_rooms_needed", "min_platforms", "can_attend_all",
]
