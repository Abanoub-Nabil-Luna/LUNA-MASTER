"""luna_insertion_sort — ترتيب بالإدراج وثنائي الإدراج.

مستقر وفعّال للبيانات شبه المرتبة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import bisect as _bisect


def insertion_sort(values):
    "ترتيب بالإدراج الخطي."
    items = list(values)
    for i in range(1, len(items)):
        key = items[i]
        j = i - 1
        while j >= 0 and items[j] > key:
            items[j + 1] = items[j]
            j -= 1
        items[j + 1] = key
    return items


def binary_insertion_sort(values):
    "إدراج بموضع ثنائي."
    items = list(values)
    for i in range(1, len(items)):
        key = items[i]
        position = _bisect.bisect_right(items, key, 0, i)
        del items[i]
        items.insert(position, key)
    return items


def shell_sort(values):
    "ترتيب صدفي بإدراج متباعد."
    items = list(values)
    size = len(items)
    gap = size // 2
    while gap > 0:
        for start in range(gap, size):
            temp = items[start]
            index = start
            while index >= gap and items[index - gap] > temp:
                items[index] = items[index - gap]
                index -= gap
            items[index] = temp
        gap //= 2
    return items


def insertion_index(sorted_values, value):
    "موضع الإدراج الصحيح."
    return _bisect.bisect_right(list(sorted_values), value)


def shifts_count(values):
    "عدد الإزاحات التي ينجزها الإدراج (مقياس الاضطراب)."
    items = list(values)
    shifts = 0
    for i in range(1, len(items)):
        key = items[i]
        j = i - 1
        while j >= 0 and items[j] > key:
            shifts += 1
            j -= 1
    return shifts


def almost_sorted_score(values):
    "نسبة الاضطراب 0..1."
    if not values:
        return 0.0
    shifts = shifts_count(values)
    worst = len(values) * (len(values) - 1) // 2
    return round(shifts / worst, 4) if worst else 0.0


def insertion_into_copy(sorted_values, value):
    "يرجع نسخة مرتبة بعد إدراج عنصر."
    items = list(sorted_values)
    _bisect.insort_right(items, value)
    return items


__all__ = [
    "insertion_sort", "binary_insertion_sort", "shell_sort",
    "insertion_index", "shifts_count", "almost_sorted_score",
    "insertion_into_copy",
]
