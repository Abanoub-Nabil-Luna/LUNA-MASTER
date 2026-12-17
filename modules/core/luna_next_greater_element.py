"""luna_next_greater_element — الأكبر التالي.

أول عنصر أكبر لكل عنصر. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def next_greater(values):
        "أول أكبر لكل عنصر، أو None."
        result = [None] * len(values)
        stack = []
        for index, value in enumerate(values):
                while stack and values[stack[-1]] < value:
                        result[stack.pop()] = value
                stack.append(index)
        return result


def next_smaller(values):
        "أول أصغر لكل عنصر، أو None."
        result = [None] * len(values)
        stack = []
        for index, value in enumerate(values):
                while stack and values[stack[-1]] > value:
                        result[stack.pop()] = value
                stack.append(index)
        return result


def prev_greater(values):
        "أول أكبر على اليسار، أو None."
        return next_greater(values[::-1])[::-1]


def next_greater_circular(values):
        "أول أكبر في مصفوفة دائرية."
        n = len(values)
        result = [None] * n
        stack = []
        for index in range(2 * n):
                value = values[index % n]
                while stack and values[stack[-1]] < value:
                        result[stack.pop()] = value
                if index < n:
                        stack.append(index)
        return result


def count_visible_pairs(values):
        "عدد الأزواج (أ, ب) حيث يوجد أكبر تالٍ."
        pairs = 0
        for i in range(len(values)):
                for j in range(i + 1, len(values)):
                        if values[j] > values[i]:
                                pairs += 1
                                break
        return pairs


__all__ = [
        "next_greater", "next_smaller", "prev_greater",
        "next_greater_circular", "count_visible_pairs",
]
