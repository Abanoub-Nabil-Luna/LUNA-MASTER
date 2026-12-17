"""luna_overlap_detector — كاشف التداخل.

تداخل الفترات الزمنية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def intervals_overlap(a, b):
        "هل فترتان تتداخلان؟"
        a_start, a_end = a
        b_start, b_end = b
        if a_end < a_start or b_end < b_start:
                raise ValueError("invalid interval")
        return a_start < b_end and b_start < a_end


def find_overlaps(intervals):
        "قائمة أزواج الفترات المتداخلة (مؤشرات)."
        overlaps = []
        for i in range(len(intervals)):
                for j in range(i + 1, len(intervals)):
                        if intervals_overlap(intervals[i], intervals[j]):
                                overlaps.append((i, j))
        return overlaps


def intersection(a, b):
        "تقاطع فترتين أو None."
        start = max(a[0], b[0])
        end = min(a[1], b[1])
        if start < end:
                return (start, end)
        return None


def union_all(intervals):
        "يدمج الفترات المتداخلة."
        if not intervals:
                return []
        ordered = sorted(intervals)
        merged = [list(ordered[0])]
        for start, end in ordered[1:]:
                if start < merged[-1][1]:
                        merged[-1][1] = max(merged[-1][1], end)
                else:
                        merged.append([start, end])
        return [tuple(pair) for pair in merged]


def covered_length(intervals):
        "الطول المغطى دون احتساب التداخل."
        merged = union_all(intervals)
        return sum(end - start for start, end in merged)


def gap_list(intervals, start=0, end=None):
        "الفجوات بين الفترات ضمن مدى."
        merged = union_all(intervals)
        gaps = []
        cursor = start
        for begin, finish in merged:
                if begin > cursor:
                        gaps.append((cursor, begin))
                cursor = max(cursor, finish)
        if end is not None and cursor < end:
                gaps.append((cursor, end))
        return gaps


__all__ = [
        "intervals_overlap", "find_overlaps", "intersection",
        "union_all", "covered_length", "gap_list",
]
