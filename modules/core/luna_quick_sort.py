"""luna_quick_sort — ترتيب سريع بمحور.

نسخة تعليمية حتمية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def quick_sort(values, key=None, reverse=False):
        "ترتيب سريع بمحور أوسط."
        values = list(values)
        if len(values) <= 1:
                return values
        def take(v):
                return v if key is None else key(v)
        pivot = take(values[len(values) // 2])
        less = [v for v in values if take(v) < pivot]
        equal = [v for v in values if take(v) == pivot]
        greater = [v for v in values if take(v) > pivot]
        out = quick_sort(less, key, reverse) + equal + quick_sort(greater, key, reverse)
        return list(reversed(out)) if reverse else out


def partition_lomuto(values, low, high):
        "تقسيم لوموتو على قائمة حية."
        values = list(values)
        pivot = values[high]
        boundary = low - 1
        for index in range(low, high):
                if values[index] <= pivot:
                        boundary += 1
                        values[boundary], values[index] = values[index], values[boundary]
        values[boundary + 1], values[high] = values[high], values[boundary + 1]
        return values, boundary + 1


def nth_smallest(values, n):
        "العنصر الترتيبي n (1-based) بالترتيب السريع."
        n = int(n)
        if n < 1 or n > len(values):
                raise IndexError("n out of range")
        values = list(values)
        low = 0
        high = len(values) - 1
        while True:
                values, pivot_index = partition_lomuto(values, low, high)
                if pivot_index == n - 1:
                        return values[pivot_index]
                if pivot_index < n - 1:
                        low = pivot_index + 1
                else:
                        high = pivot_index - 1


def median_quick(values):
        "وسيط عبر الترتيب الانتقائي."
        size = len(values)
        if size == 0:
                raise ValueError("empty values")
        if size % 2 == 1:
                return nth_smallest(values, size // 2 + 1)
        return (nth_smallest(values, size // 2) + nth_smallest(values, size // 2 + 1)) / 2


def quicksort_inplace_steps(values):
        "عدد خطوات التقسيم التقريبية للترتيب."
        values = list(values)
        steps = 0

        def sort_range(low, high):
                nonlocal steps
                if low >= high:
                        return
                steps += 1
                values, pivot_index = partition_lomuto(values, low, high)
                sort_range(low, pivot_index - 1)
                sort_range(pivot_index + 1, high)

        sort_range(0, len(values) - 1)
        return values, steps


__all__ = ["quick_sort", "partition_lomuto", "nth_smallest", "median_quick", "quicksort_inplace_steps"]
