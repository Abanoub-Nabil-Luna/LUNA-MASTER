"""luna_merge_sort — ترتيب بالدمج المستقر.

خوارزمية كلاسيكية بلا مكتبات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def merge_sort(values, key=None, reverse=False):
        "يرتب بدمج مستقر."
        values = list(values)
        if len(values) <= 1:
                return values
        middle = len(values) // 2
        left = merge_sort(values[:middle], key, reverse)
        right = merge_sort(values[middle:], key, reverse)
        return _merge(left, right, key, reverse)


def _merge(left, right, key, reverse):
        out = []
        i = 0
        j = 0
        def take(v):
                return v if key is None else key(v)
        while i < len(left) and j < len(right):
                a = take(left[i])
                b = take(right[j])
                if (b < a) if reverse else (a <= b):
                        out.append(left[i])
                        i += 1
                else:
                        out.append(right[j])
                        j += 1
        out.extend(left[i:])
        out.extend(right[j:])
        return out


def merge_sorted_streams(stream_a, stream_b, key=None):
        "يدمج مجرى مرتبين."
        return _merge(list(stream_a), list(stream_b), key, False)


def inversion_count(values):
        "عدد الانعكاسات بخوارزمية الدمج."
        def count(seq):
                if len(seq) <= 1:
                        return seq, 0
                middle = len(seq) // 2
                left, count_left = count(seq[:middle])
                right, count_right = count(seq[middle:])
                merged = []
                i = 0
                j = 0
                inversions = count_left + count_right
                while i < len(left) and j < len(right):
                        if left[i] <= right[j]:
                                merged.append(left[i])
                                i += 1
                        else:
                                merged.append(right[j])
                                j += 1
                                inversions += len(left) - i
                merged.extend(left[i:])
                merged.extend(right[j:])
                return merged, inversions
        _, total = count(list(values))
        return total


def runs_of_order(values):
        "أطوال التتابعات التصاعدية."
        values = list(values)
        runs = []
        if not values:
                return runs
        length = 1
        for index in range(1, len(values)):
                if values[index - 1] <= values[index]:
                        length += 1
                else:
                        runs.append(length)
                        length = 1
        runs.append(length)
        return runs


__all__ = ["merge_sort", "merge_sorted_streams", "inversion_count", "runs_of_order"]
