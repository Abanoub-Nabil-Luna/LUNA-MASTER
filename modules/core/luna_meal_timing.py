"""luna_meal_timing — توقيت الوجبات.

جدولة الوجبات على مدار اليوم. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

DEFAULT_SLOTS = {
    "breakfast": 8,
    "lunch": 13,
    "dinner": 20,
}


def validate_hour(hour):
        "التحقق من الساعة."
        hour = int(hour)
        return 0 <= hour <= 23


def build_schedule(slots=None):
        "بناء الجدول."
        slots = slots or DEFAULT_SLOTS
        if not isinstance(slots, dict) or not slots:
                raise ValueError("slots must be non-empty dict")
        for slot, hour in slots.items():
                if not validate_hour(hour):
                        raise ValueError("bad hour for: " + slot)
        return dict(slots)


def gap_hours(schedule):
        "أكبر فجوة بين الوجبات."
        schedule = build_schedule(schedule)
        hours = sorted(schedule.values())
        gaps = []
        for i in range(1, len(hours)):
                gaps.append(hours[i] - hours[i - 1])
        return max(gaps) if gaps else 24


def next_meal(schedule, now):
        "الوجبة القادمة."
        schedule = build_schedule(schedule)
        now = int(now)
        if not validate_hour(now):
                raise ValueError("bad now hour")
        candidates = [(slot, hour) for slot, hour in schedule.items() if hour >= now]
        if candidates:
                return min(candidates, key=lambda pair: (pair[1], pair[0]))[0]
        return sorted(schedule.items(), key=lambda pair: (pair[1], pair[0]))[0][0]


def eating_window(schedule):
        "نافذة الأكل بالساعات."
        schedule = build_schedule(schedule)
        hours = sorted(schedule.values())
        return hours[-1] - hours[0]


def regularity_score(schedule, actual):
        "درجة الالتزام بالجدول."
        schedule = build_schedule(schedule)
        if not isinstance(actual, dict) or not actual:
                raise ValueError("actual must be non-empty dict")
        diffs = []
        for slot, hour in actual.items():
                if slot not in schedule:
                        raise KeyError("unknown slot: " + slot)
                diffs.append(abs(int(hour) - schedule[slot]))
        if not diffs:
                return 100.0
        avg = sum(diffs) / len(diffs)
        return round(max(100.0 - avg * 10.0, 0.0), 1)


__all__ = [
    "DEFAULT_SLOTS", "validate_hour", "build_schedule",
    "gap_hours", "next_meal", "eating_window", "regularity_score",
]
