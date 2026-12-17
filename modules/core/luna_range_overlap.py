"""luna_range_overlap — تقاطع المجالات.

تداخل أزواج بداية ونهاية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def overlap_length(left, right):
        "طول تقاطع مجالين (بداية، نهاية)."
        left_start, left_end = int(left[0]), int(left[1])
        right_start, right_end = int(right[0]), int(right[1])
        if left_start > left_end or right_start > right_end:
                raise ValueError("bad intervals")
        start = max(left_start, right_start)
        end = min(left_end, right_end)
        return max(0, end - start + 1)


def do_overlap(left, right, touch_counts=False):
        "هل يتداخل المجالان؟"
        left_start, left_end = int(left[0]), int(left[1])
        right_start, right_end = int(right[0]), int(right[1])
        if touch_counts:
                return left_start <= right_end and right_start <= left_end
        return left_start < right_end and right_start < left_end


def overlap_interval(left, right):
        "مجال التقاطع أو None."
        left_start, left_end = int(left[0]), int(left[1])
        right_start, right_end = int(right[0]), int(right[1])
        start = max(left_start, right_start)
        end = min(left_end, right_end)
        if start <= end:
                return (start, end)
        return None


def union_length(intervals):
        "طول الاتحاد لمجموعة مجالات."
        ordered = sorted((int(s), int(e)) for s, e in intervals)
        total = 0
        current_start = current_end = None
        for start, end in ordered:
                if current_start is None:
                        current_start, current_end = start, end
                elif start <= current_end + 1:
                        current_end = max(current_end, end)
                else:
                        total += current_end - current_start + 1
                        current_start, current_end = start, end
        if current_start is not None:
                total += current_end - current_start + 1
        return total


def overlapping_pairs(intervals):
        "عدد أزواج المجالات المتداخلة."
        intervals = [(int(s), int(e)) for s, e in intervals]
        count = 0
        for i in range(len(intervals)):
                for j in range(i + 1, len(intervals)):
                        if do_overlap(intervals[i], intervals[j]):
                                count += 1
        return count


__all__ = [
        "overlap_length", "do_overlap", "overlap_interval",
        "union_length", "overlapping_pairs",
]
