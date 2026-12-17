"""luna_search_binary — بحث ثنائي وتنويعاته.

مواضع أولى/أخيرة وعدد التكرارات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import bisect as _bisect


def binary_search(sorted_values, target):
    "يرجع فهرس الهدف أو None."
    low = 0
    high = len(sorted_values) - 1
    while low <= high:
        mid = (low + high) // 2
        value = sorted_values[mid]
        if value == target:
            return mid
        if value < target:
            low = mid + 1
        else:
            high = mid - 1
    return None


def lower_bound(sorted_values, target):
    "أول فهرس بعنصر >= الهدف."
    return _bisect.bisect_left(list(sorted_values), target)


def upper_bound(sorted_values, target):
    "أول فهرس بعنصر > الهدف."
    return _bisect.bisect_right(list(sorted_values), target)


def find_first(sorted_values, target):
    "أول ظهور."
    index = lower_bound(sorted_values, target)
    if index < len(sorted_values) and sorted_values[index] == target:
        return index
    return None


def find_last(sorted_values, target):
    "آخر ظهور."
    index = upper_bound(sorted_values, target)
    if index > 0 and sorted_values[index - 1] == target:
        return index - 1
    return None


def count_occurrences(sorted_values, target):
    "عدد مرات الظهور."
    return upper_bound(sorted_values, target) - lower_bound(sorted_values, target)


def contains(sorted_values, target):
    "هل الهدف موجود؟"
    return binary_search(sorted_values, target) is not None


def closest_value(sorted_values, target):
    "أقرب قيمة (الأصغر عند التعادل)."
    if not sorted_values:
        raise ValueError("empty sequence")
    index = lower_bound(sorted_values, target)
    candidates = []
    if index < len(sorted_values):
        candidates.append(sorted_values[index])
    if index > 0:
        candidates.append(sorted_values[index - 1])
    return min(candidates, key=lambda v: (abs(v - target), v))


def insertion_point(sorted_values, target):
    "موضع الإدراج للحفاظ على الترتيب."
    return lower_bound(sorted_values, target)


def range_slice(sorted_values, low, high):
    "شريحة القيم في [low، high)."
    start = lower_bound(sorted_values, low)
    end = upper_bound(sorted_values, high)
    return list(sorted_values)[start:end]


def rotated_search(values, target):
    "بحث في مصفوفة مرتبة مُدارة."
    values = list(values)
    low = 0
    high = len(values) - 1
    while low <= high:
        mid = (low + high) // 2
        if values[mid] == target:
            return mid
        if values[low] <= values[mid]:
            if values[low] <= target < values[mid]:
                high = mid - 1
            else:
                low = mid + 1
        else:
            if values[mid] < target <= values[high]:
                low = mid + 1
            else:
                high = mid - 1
    return None


def binary_search_descending(sorted_values, target):
    "بحث في قائمة مرتبة تنازليًا."
    low = 0
    high = len(sorted_values) - 1
    while low <= high:
        mid = (low + high) // 2
        value = sorted_values[mid]
        if value == target:
            return mid
        if value > target:
            low = mid + 1
        else:
            high = mid - 1
    return None


__all__ = [
    "binary_search", "lower_bound", "upper_bound", "find_first",
    "find_last", "count_occurrences", "contains", "closest_value",
    "insertion_point", "range_slice", "rotated_search",
    "binary_search_descending",
]
