"""luna_gnome_sort — ترتيب القزم البسيط.

تبديل متجاور حتى الاستقرار. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def gnome_sort(values, reverse=False):
        "ترتيب القزم."
        values = list(values)
        index = 0
        size = len(values)
        while index < size:
                if index == 0:
                        index += 1
                        continue
                left = values[index - 1]
                right = values[index]
                out_of_order = left < right if reverse else left > right
                if out_of_order:
                        values[index - 1], values[index] = right, left
                        index -= 1
                else:
                        index += 1
        return values


def gnome_sort_with_steps(values):
        "ترتيب مع عدّ المقارنات والتبديلات."
        values = list(values)
        index = 0
        comparisons = 0
        swaps = 0
        size = len(values)
        while index < size:
                if index == 0:
                        index += 1
                        continue
                comparisons += 1
                if values[index - 1] > values[index]:
                        values[index - 1], values[index] = values[index], values[index - 1]
                        swaps += 1
                        index -= 1
                else:
                        index += 1
        return values, {"comparisons": comparisons, "swaps": swaps}


def is_sorted(values):
        "هل مرتب تصاعديًا؟"
        return all(values[i] <= values[i + 1] for i in range(len(values) - 1))


def sorted_until_first_drop(values):
        "طول البادئة المرتبة."
        length = 1
        for index in range(1, len(values)):
                if values[index - 1] <= values[index]:
                        length += 1
                else:
                        break
        return length if values else 0


__all__ = ["gnome_sort", "gnome_sort_with_steps", "is_sorted", "sorted_until_first_drop"]
