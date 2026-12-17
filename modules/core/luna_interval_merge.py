"""luna_interval_merge — دمج وتقاطع المجالات الزمنية والفترات.

فترات مغلقة مع فرز ودمج وتغطية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def validate_intervals(intervals):
    "يتحقق من صحة الفترات."
    out = []
    for start, end in intervals:
        start, end = float(start), float(end)
        if start > end:
            raise ValueError("start > end in: " + str((start, end)))
        out.append((start, end))
    return out


def merge(intervals, gap=0.0):
    "يدمج الفترات المتداخلة أو المتلاصقة."
    data = sorted(validate_intervals(intervals))
    if not data:
        return []
    merged = [data[0]]
    for start, end in data[1:]:
        last_start, last_end = merged[-1]
        if start <= last_end + gap:
            merged[-1] = (last_start, max(last_end, end))
        else:
            merged.append((start, end))
    return merged


def intersection(a, b):
    "تقاطع قائمتي فترات."
    a = sorted(validate_intervals(a))
    b = sorted(validate_intervals(b))
    out = []
    i = j = 0
    while i < len(a) and j < len(b):
        start = max(a[i][0], b[j][0])
        end = min(a[i][1], b[j][1])
        if start <= end:
            out.append((start, end))
        if a[i][1] < b[j][1]:
            i += 1
        else:
            j += 1
    return out


def union(a, b):
    "اتحاد قائمتين."
    return merge(list(a) + list(b))


def subtract(a, b):
    "يرجع أجزاء a غير مغطاة بـ b."
    a = sorted(validate_intervals(a))
    b = merge(b)
    out = []
    for start, end in a:
        pieces = [(start, end)]
        for bs, be in b:
            nxt = []
            for ps, pe in pieces:
                if be <= ps or bs >= pe:
                    nxt.append((ps, pe))
                    continue
                if ps < bs:
                    nxt.append((ps, bs))
                if pe > be:
                    nxt.append((be, pe))
            pieces = nxt
        out.extend(pieces)
    return out


def total_coverage(intervals):
    "الطول الكلي بعد الدمج."
    return round(sum(end - start for start, end in merge(intervals)), 6)


def gaps(intervals, bounds=None):
    "الفجوات بين الفترات."
    merged = merge(intervals)
    if not merged:
        if bounds:
            return [tuple(bounds)]
        return []
    out = []
    if bounds:
        b_start, b_end = float(bounds[0]), float(bounds[1])
        if merged[0][0] > b_start:
            out.append((b_start, merged[0][0]))
    for (s1, e1), (s2, e2) in zip(merged, merged[1:]):
        if s2 > e1:
            out.append((e1, s2))
    if bounds:
        b_start, b_end = float(bounds[0]), float(bounds[1])
        if merged[-1][1] < b_end:
            out.append((merged[-1][1], b_end))
    return out


def contains(intervals, point):
    "هل النقطة داخل أي فترة؟"
    point = float(point)
    return any(start <= point <= end for start, end in intervals)


def covers(intervals, target):
    "هل تغطي الفترات فترة هدف كاملة؟"
    return total_coverage(intersection(merge(intervals), [tuple(target)])) >= (
        float(target[1]) - float(target[0]) - 1e-9
    )


def clip(intervals, bounds):
    "يقصّ الفترات داخل حدود."
    lo, hi = float(bounds[0]), float(bounds[1])
    out = []
    for start, end in validate_intervals(intervals):
        clipped_start = max(start, lo)
        clipped_end = min(end, hi)
        if clipped_start <= clipped_end:
            out.append((clipped_start, clipped_end))
    return out


__all__ = [
    "validate_intervals", "merge", "intersection", "union", "subtract",
    "total_coverage", "gaps", "contains", "covers", "clip",
]
