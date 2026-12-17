"""luna_sorted_squares — مربعات مرتبة.

مربعات قائمة مرتبة بمؤشرين. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def sorted_squares(values):
        "مربعات قائمة مرتبة تصاعديًا مع نتيجة مرتبة."
        values = [int(v) for v in values]
        size = len(values)
        out = [0] * size
        left = 0
        right = size - 1
        position = size - 1
        while left <= right:
                left_sq = values[left] * values[left]
                right_sq = values[right] * values[right]
                if left_sq > right_sq:
                        out[position] = left_sq
                        left += 1
                else:
                        out[position] = right_sq
                        right -= 1
                position -= 1
        return out


def sorted_squares_naive(values):
        "نفس النتيجة بالترتيب المباشر (للتدقيق)."
        return sorted(int(v) * int(v) for v in values)


def merge_sorted_squares(left, right):
        "يدمج مربعين مرتبين."
        return sorted(set(sorted_squares(left)) | set(sorted_squares(right)))


def count_negative_squares(values):
        "عدد السوالب المربعة (أي عدد السوالب)."
        values = [int(v) for v in values]
        from bisect import bisect_left
        return bisect_left(values, 0)


def abs_sorted(values):
        "ترتيب حسب القيمة المطلقة."
        return sorted(values, key=abs)


__all__ = [
        "sorted_squares", "sorted_squares_naive", "merge_sorted_squares",
        "count_negative_squares", "abs_sorted",
]
