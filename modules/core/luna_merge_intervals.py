"""luna_merge_intervals — دمج وتنسيق الفترات.

فترات صحيحة مغلقة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def _validate_intervals(intervals):
    "يتحقق من صحة الفترات."
    out = []
    for interval in intervals:
        start, end = interval
        if start > end:
            raise ValueError("start exceeds end")
        out.append((int(start), int(end)))
    return sorted(out)


def merge(intervals):
    "يدمج المتداخلة والمتلاصقة."
    ordered = _validate_intervals(intervals)
    if not ordered:
        return []
    out = [list(ordered[0])]
    for start, end in ordered[1:]:
        if start <= out[-1][1] + 1:
            out[-1][1] = max(out[-1][1], end)
        else:
            out.append([start, end])
    return [tuple(pair) for pair in out]


def total_coverage(intervals):
    "طول التغطية بعد الدمج."
    merged = merge(intervals)
    return sum(end - start + 1 for start, end in merged)


def intersect(a, b):
    "تقاطع قائمتَي فترات."
    left = merge(a)
    right = merge(b)
    out = []
    i = 0
    j = 0
    while i < len(left) and j < len(right):
        start = max(left[i][0], right[j][0])
        end = min(left[i][1], right[j][1])
        if start <= end:
            out.append((start, end))
        if left[i][1] < right[j][1]:
            i += 1
        else:
            j += 1
    return out


def subtract(intervals, cut):
    "يطرح فترة من المجموعة."
    out = []
    cut_start, cut_end = cut
    for start, end in merge(intervals):
        if end < cut_start or start > cut_end:
            out.append((start, end))
            continue
        if start < cut_start:
            out.append((start, cut_start - 1))
        if end > cut_end:
            out.append((cut_end + 1, end))
    return [pair for pair in out if pair[0] <= pair[1]]


def gaps(intervals, bounds=None):
    "الفجوات داخل الحدود."
    merged = merge(intervals)
    if not merged:
        if bounds:
            return [tuple(bounds)]
        return []
    out = []
    if bounds and bounds[0] < merged[0][0]:
        out.append((bounds[0], merged[0][0] - 1))
    for index in range(1, len(merged)):
        previous_end = merged[index - 1][1]
        current_start = merged[index][0]
        if current_start > previous_end + 1:
            out.append((previous_end + 1, current_start - 1))
    if bounds and merged[-1][1] < bounds[1]:
        out.append((merged[-1][1] + 1, bounds[1]))
    return out


def contains(intervals, point):
    "هل النقطة مغطاة؟"
    for start, end in intervals:
        if start <= point <= end:
            return True
    return False


def largest_free_block(intervals, bounds):
    "أكبر فجوة داخل الحدود."
    free = gaps(intervals, bounds)
    if not free:
        return 0
    return max(end - start + 1 for start, end in free)


__all__ = [
    "merge", "total_coverage", "intersect", "subtract", "gaps",
    "contains", "largest_free_block",
]
