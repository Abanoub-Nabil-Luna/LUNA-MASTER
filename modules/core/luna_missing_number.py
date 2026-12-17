"""luna_missing_number — العدد المفقود.

إيجاد الناقص من 0..n بأكس-أور. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def find_missing(values, n=None):
        "العدد المفقود من 0..n."
        values = [int(v) for v in values]
        n = len(values) if n is None else int(n)
        expected = n * (n + 1) // 2
        return expected - sum(values)


def find_missing_xor(values, n=None):
        "نفس البحث بأكس-أور."
        values = [int(v) for v in values]
        n = len(values) if n is None else int(n)
        result = n
        for index, value in enumerate(values):
                result ^= index ^ value
        return result


def find_missing_sorted(sorted_values):
        "العدد المفقود في قائمة مرتبة بالبحث الثنائي."
        values = list(sorted_values)
        lo, hi = 0, len(values)
        while lo < hi:
                mid = (lo + hi) // 2
                if values[mid] == mid:
                        lo = mid + 1
                else:
                        hi = mid
        return lo


def find_missing_multiple(values, n):
        "كل الأعداد المفقودة من 0..n."
        values = [int(v) for v in values]
        n = int(n)
        present = set(values)
        return [value for value in range(n + 1) if value not in present]


def missing_smallest_positive(values):
        "أصغر عدد موجب غير موجود."
        values = [int(v) for v in values]
        size = len(values)
        for index in range(size):
                while 1 <= values[index] <= size and values[values[index] - 1] != values[index]:
                        target = values[index] - 1
                        values[index], values[target] = values[target], values[index]
        for index in range(size):
                if values[index] != index + 1:
                        return index + 1
        return size + 1


__all__ = [
        "find_missing", "find_missing_xor", "find_missing_sorted",
        "find_missing_multiple", "missing_smallest_positive",
]
