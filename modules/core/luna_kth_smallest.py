"""luna_kth_smallest — أصغر عنصر k.

اختيار العنصر k بكومة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations
import heapq


def kth_smallest(values, k):
        "أصغر عنصر ترتيبه k (1-مفهرس)."
        k = int(k)
        if k <= 0:
                raise ValueError("k must be positive")
        if len(values) < k:
                raise IndexError("k exceeds length")
        return heapq.nsmallest(k, values)[-1]


def kth_largest(values, k):
        "أكبر عنصر ترتيبه k (1-مفهرس)."
        k = int(k)
        if k <= 0:
                raise ValueError("k must be positive")
        if len(values) < k:
                raise IndexError("k exceeds length")
        return heapq.nlargest(k, values)[-1]


def smallest_k(values, k):
        "أصغر k عناصر مرتبة."
        k = int(k)
        if k < 0:
                raise ValueError("k must be >= 0")
        return heapq.nsmallest(k, values)


def largest_k(values, k):
        "أكبر k عناصر تنازليًا."
        k = int(k)
        if k < 0:
                raise ValueError("k must be >= 0")
        return heapq.nlargest(k, values)


def median_unsorted(values):
        "وسيط قائمة غير مرتبة."
        if not values:
                raise ValueError("empty")
        ordered = sorted(values)
        n = len(ordered)
        mid = n // 2
        if n % 2 == 1:
                return ordered[mid]
        return (ordered[mid - 1] + ordered[mid]) / 2


def quick_select(values, k):
        "اختيار سريع لأصغر k (1-مفهرس)."
        k = int(k)
        if k <= 0 or len(values) < k:
                raise IndexError("bad k")
        pivot = values[len(values) // 2]
        smaller = [v for v in values if v < pivot]
        equal = [v for v in values if v == pivot]
        larger = [v for v in values if v > pivot]
        if k <= len(smaller):
                return quick_select(smaller, k)
        if k <= len(smaller) + len(equal):
                return pivot
        return quick_select(larger, k - len(smaller) - len(equal))


__all__ = [
        "kth_smallest", "kth_largest", "smallest_k", "largest_k",
        "median_unsorted", "quick_select",
]
