"""luna_kth_smallest — الصغير رقم k.

ترتيب جزئي وكومة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations
import heapq


def kth_smallest(values, k):
        "العنصر الصغير رقم k (من 1)."
        values = [int(v) for v in values]
        k = int(k)
        if k <= 0 or k > len(values):
                raise ValueError("k out of range")
        return sorted(values)[k - 1]


def kth_largest(values, k):
        "العنصر الكبير رقم k."
        values = [int(v) for v in values]
        k = int(k)
        if k <= 0 or k > len(values):
                raise ValueError("k out of range")
        return sorted(values)[-k]


def k_smallest(values, k):
        "أصغر k عنصرًا."
        values = [int(v) for v in values]
        k = int(k)
        if k < 0 or k > len(values):
                raise ValueError("k out of range")
        return heapq.nsmallest(k, values)


def k_largest(values, k):
        "أكبر k عنصرًا."
        values = [int(v) for v in values]
        k = int(k)
        if k < 0 or k > len(values):
                raise ValueError("k out of range")
        return heapq.nlargest(k, values)


def kth_smallest_stream(stream_values, queries):
        "أجوبة استعلامات كث رقم k على دفق."
        results = []
        window = []
        for value in stream_values:
                window.append(int(value))
        for k in queries:
                k = int(k)
                if k <= 0 or k > len(window):
                        results.append(None)
                else:
                        results.append(sorted(window)[k - 1])
        return results


def quickselect_kth(values, k):
        "اختيار سريع بمتوسط O(n)."
        values = [int(v) for v in values]
        k = int(k)
        if k <= 0 or k > len(values):
                raise ValueError("k out of range")
        target = k - 1
        lo, hi = 0, len(values) - 1
        while True:
                if lo == hi:
                        return values[lo]
                pivot = values[(lo + hi) // 2]
                left, right = lo, hi
                while left <= right:
                        while values[left] < pivot:
                                left += 1
                        while values[right] > pivot:
                                right -= 1
                        if left <= right:
                                values[left], values[right] = values[right], values[left]
                                left += 1
                                right -= 1
                if target <= right:
                        hi = right
                elif target >= left:
                        lo = left
                else:
                        return values[target]


__all__ = [
        "kth_smallest", "kth_largest", "k_smallest", "k_largest",
        "kth_smallest_stream", "quickselect_kth",
]
