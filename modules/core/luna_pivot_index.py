"""luna_pivot_index — فهرس المحور.

تساوي مجاميع الجانبين. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def pivot_index(values):
        "أول فهرس يتساوى عنده مجموع الجانبين، أو -1."
        values = list(values)
        total = sum(values)
        left = 0
        for index, value in enumerate(values):
                if left == total - left - value:
                        return index
                left += value
        return -1


def all_pivot_indices(values):
        "كل فهارس المحور."
        values = list(values)
        total = sum(values)
        left = 0
        out = []
        for index, value in enumerate(values):
                if left == total - left - value:
                        out.append(index)
                left += value
        return out


def left_sum_right_sum(values, index):
        "مجموعا جانبي فهرس معين."
        values = list(values)
        index = int(index)
        if not (0 <= index < len(values)):
                raise IndexError("bad index")
        left = sum(values[:index])
        right = sum(values[index + 1:])
        return left, right


def pivot_index products = None
