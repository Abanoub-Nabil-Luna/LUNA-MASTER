"""luna_calendar_free_slots — فتحات التقويم الحرة.

حساب الأوقات المتاحة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

MINUTES_PER_DAY = 24 * 60


def merge_busy(busy):
        "يدمج الفترات المشغولة."
        if not busy:
                return []
        ordered = sorted(busy)
        merged = [list(ordered[0])]
        for start, end in ordered[1:]:
                if start <= merged[-1][1]:
                        merged[-1][1] = max(merged[-1][1], end)
                else:
                        merged.append([start, end])
        return [tuple(pair) for pair in merged]


def free_slots(busy, day_start=540, day_end=1080, min_duration=30):
        "فتحات حرة بطول كافٍ."
        merged = merge_busy(busy)
        free = []
        cursor = day_start
        for start, end in merged:
                if start > cursor:
                        free.append((cursor, start))
                cursor = max(cursor, end)
        if cursor < day_end:
                free.append((cursor, day_end))
        min_duration = int(min_duration)
        return [(start, end) for start, end in free if end - start >= min_duration]


def slots_between(busy_a, busy_b, duration, day_start=540, day_end=1080):
        "فتحات مشتركة بين تقويمين لمدة محددة."
        combined = list(busy_a) + list(busy_b)
        free = free_slots(combined, day_start, day_end, min_duration=0)
        duration = int(duration)
        if duration <= 0:
                raise ValueError("duration must be positive")
        return [(start, start + duration) for start, end in free if end - start >= duration]


def next_available(busy, duration, day_start=540, day_end=1080):
        "أول وقت متاح أو None."
        candidates = slots_between([], busy, duration, day_start, day_end)
        return candidates[0] if candidates else None


def busy_percentage(busy, day_start=540, day_end=1080):
        "نسبة الانشغال من نطاق اليوم."
        span = day_end - day_start
        if span <= 0:
                raise ValueError("bad day range")
        merged = merge_busy(busy)
        covered = sum(max(0, min(end, day_end) - max(start, day_start)) for start, end in merged)
        return round(covered * 100 / span, 2)


__all__ = [
        "merge_busy", "free_slots", "slots_between", "next_available",
        "busy_percentage", "MINUTES_PER_DAY",
]
