"""luna_kadane — أكبر مجموع متتابع.

خوارزمية كادين وبدائل. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def max_subarray_sum(values):
        "أكبر مجموع متتابع (كادين)."
        values = list(values)
        if not values:
                raise ValueError("empty values")
        best = current = values[0]
        for value in values[1:]:
                current = max(value, current + value)
                best = max(best, current)
        return best


def max_subarray_bounds(values):
        "أكبر مجموع مع حدوده."
        values = list(values)
        if not values:
                raise ValueError("empty values")
        best = current = values[0]
        best_start = best_end = 0
        start = 0
        for index in range(1, len(values)):
                if values[index] > current + values[index]:
                        current = values[index]
                        start = index
                else:
                        current += values[index]
                if current > best:
                        best = current
                        best_start = start
                        best_end = index
        return best, (best_start, best_end)


def min_subarray_sum(values):
        "أصغر مجموع متتابع."
        values = list(values)
        if not values:
                raise ValueError("empty values")
        best = current = values[0]
        for value in values[1:]:
                current = min(value, current + value)
                best = min(best, current)
        return best


def max_circular_sum(values):
        "أكبر مجموع دائري."
        values = list(values)
        if not values:
                raise ValueError("empty values")
        total = sum(values)
        straight = max_subarray_sum(values)
        inverted = [-v for v in values]
        wrapped = total + max_subarray_sum(inverted)
        if wrapped == 0:
                return straight
        return max(straight, wrapped)


def max_product_subarray(values):
        "أكبر جداء متتابع."
        values = list(values)
        if not values:
                raise ValueError("empty values")
        best = values[0]
        max_here = min_here = values[0]
        for value in values[1:]:
                candidates = (value, max_here * value, min_here * value)
                max_here = max(candidates)
                min_here = min(candidates)
                best = max(best, max_here)
        return best


__all__ = [
        "max_subarray_sum", "max_subarray_bounds", "min_subarray_sum",
        "max_circular_sum", "max_product_subarray",
]
