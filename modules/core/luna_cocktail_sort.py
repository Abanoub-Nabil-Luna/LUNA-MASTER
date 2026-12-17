"""luna_cocktail_sort — ترتيب الكوكتيل ثنائي الاتجاه.

فقاعات ذهابًا وإيابًا. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def cocktail_sort(values):
        "ترتيب كوكتيل تصاعدي."
        values = list(values)
        start = 0
        end = len(values) - 1
        swapped = True
        while swapped and start < end:
                swapped = False
                for index in range(start, end):
                        if values[index] > values[index + 1]:
                                values[index], values[index + 1] = values[index + 1], values[index]
                                swapped = True
                if not swapped:
                        break
                end -= 1
                for index in range(end, start, -1):
                        if values[index - 1] > values[index]:
                                values[index - 1], values[index] = values[index], values[index - 1]
                                swapped = True
                start += 1
        return values


def bubble_passes_needed(values):
        "عدد مرات الفقاعة حتى الاكتمال."
        values = list(values)
        passes = 0
        size = len(values)
        for _ in range(size):
                swapped = False
                for index in range(size - 1):
                        if values[index] > values[index + 1]:
                                values[index], values[index + 1] = values[index + 1], values[index]
                                swapped = True
                passes += 1
                if not swapped:
                        break
        return passes


def nearly_sorted_distance(values):
        "عدد التبديلات المجاورة للاستقرار."
        values = list(values)
        swaps = 0
        swapped = True
        while swapped:
                swapped = False
                for index in range(len(values) - 1):
                        if values[index] > values[index + 1]:
                                values[index], values[index + 1] = values[index + 1], values[index]
                                swaps += 1
                                swapped = True
        return swaps


__all__ = ["cocktail_sort", "bubble_passes_needed", "nearly_sorted_distance"]
