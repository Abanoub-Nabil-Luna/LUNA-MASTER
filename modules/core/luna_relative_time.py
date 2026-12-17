"""luna_relative_time — أزمنة نسبية ومقارنات طوابع.

مقارنات قبل/بعد/نفس اللحظة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

TOLERANCE = 1


def compare(ts_a, ts_b, tolerance=TOLERANCE):
    "مقارنة طابعين: -1/0/1."
    ts_a = int(ts_a)
    ts_b = int(ts_b)
    tolerance = int(tolerance)
    if abs(ts_a - ts_b) <= tolerance:
        return 0
    return -1 if ts_a < ts_b else 1


def is_before(ts, reference):
    "هل الطابع قبل المرجع؟"
    return compare(ts, reference) == -1


def is_after(ts, reference):
    "هل الطابع بعد المرجع؟"
    return compare(ts, reference) == 1


def is_same(ts, reference, tolerance=TOLERANCE):
    "هل الطابعان متطابقان ضمن تسامح؟"
    return compare(ts, reference, tolerance) == 0


def label_for(ts, now):
    "تصنيف زمني: قادم/حالي/ماضٍ."
    result = compare(ts, now)
    if result == 0:
        return "حالي"
    return "قادم" if result == 1 else "ماضٍ"


def closest(events, target):
    "أقرب حدث لطابع."
    events = list(events)
    if not events:
        raise ValueError("no events")
    return min(events, key=lambda ts: abs(int(ts) - int(target)))


def earliest(events):
    "أقدم طابع."
    events = list(events)
    if not events:
        raise ValueError("no events")
    return min(int(ts) for ts in events)


def latest(events):
    "أحدث طابع."
    events = list(events)
    if not events:
        raise ValueError("no events")
    return max(int(ts) for ts in events)


def within_window(ts, start, end):
    "هل الطابع داخل نافذة شاملة؟"
    start = int(start)
    end = int(end)
    if end < start:
        start, end = end, start
    return start <= int(ts) <= end


def overlaps(a_start, a_end, b_start, b_end):
    "هل تتراكب نافذتان؟"
    return max(int(a_start), int(b_start)) <= min(int(a_end), int(b_end))


def age_buckets(timestamps, now, boundaries):
    "يجمع الطوابع في فئات عمرية."
    boundaries = sorted(int(b) for b in boundaries)
    buckets = {("<" + str(boundaries[0])): 0 for _ in (0,)} if boundaries else {}
    labels = []
    previous = 0
    for bound in boundaries:
        labels.append((previous, bound, str(previous) + "-" + str(bound)))
        previous = bound
    labels.append((previous, float("inf"), ">" + str(previous)))
    buckets = {label: 0 for _, _, label in labels}
    for ts in timestamps:
        age = max(0, int(now) - int(ts))
        for low, high, label in labels:
            if low <= age <= high:
                buckets[label] += 1
                break
    return buckets


def sequence_gaps(timestamps):
    "الفواصل بين طوابع مرتبة."
    ordered = sorted(int(ts) for ts in timestamps)
    return [b - a for a, b in zip(ordered, ordered[1:])]


__all__ = [
    "TOLERANCE", "compare", "is_before", "is_after", "is_same",
    "label_for", "closest", "earliest", "latest", "within_window",
    "overlaps", "age_buckets", "sequence_gaps",
]
