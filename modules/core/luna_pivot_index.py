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


def equilibrium_count(values):
        "عدد فهارس التوازن الكلية."
        return len(all_pivot_indices(values))


def split_balanced(values):
        "أقرب فهرس يوازن القائمة أو None."
        index = pivot_index(values)
        return None if index == -1 else index


def middle_sum_split(values):
        "يقسم القائمة إلى جزأين بأقل فرق مجموع (موضع قطع)."
        values = list(values)
        if not values:
                return None
        total = sum(values)
        left = 0
        best_index = 0
        best_diff = None
        for index in range(len(values) - 1):
                left += values[index]
                right = total - left
                diff = abs(left - right)
                if best_diff is None or diff < best_diff:
                        best_diff = diff
                        best_index = index + 1
        return best_index


__all__ = [
        "pivot_index", "all_pivot_indices", "left_sum_right_sum",
        "equilibrium_count", "split_balanced", "middle_sum_split",
]
