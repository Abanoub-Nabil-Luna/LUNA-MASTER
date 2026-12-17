"""luna_prefix_max — مجاميع وأقصيات البادئات.

مجاميع بادئة ومتوسطات متحركة سريعة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def prefix_sums(values):
        "مجاميع البادئات التراكمية."
        out = []
        total = 0
        for value in values:
                total += value
                out.append(total)
        return out


def range_sum(values, left, right):
        "مجموع المجال [left, right] شامل بمجاميع بادئة."
        values = list(values)
        left = int(left)
        right = int(right)
        if not (0 <= left <= right < len(values)):
                raise IndexError("bad range")
        acc = [0]
        for value in values:
                acc.append(acc[-1] + value)
        return acc[right + 1] - acc[left]


def count_range_sums_leq(values, target):
        "عدد أزواج البادئات التي فرقها ≤ الهدف (عدّاد بسيط)."
        acc = prefix_sums(values)
        count = 0
        for start in range(len(acc)):
                for end in range(start + 1, len(acc)):
                        if acc[end] - acc[start] <= target:
                                count += 1
        return count


def equilibrium_index(values):
        "أول فهرس يتساوى مجموع جانبيه، أو -1."
        values = list(values)
        total = sum(values)
        left = 0
        for index, value in enumerate(values):
                if left == total - left - value:
                        return index
                left += value
        return -1


def weighted_prefix(values, weights):
        "مجموع مرجّح تراكمي."
        if len(values) != len(weights):
                raise ValueError("length mismatch")
        out = []
        total = 0
        for value, weight in zip(values, weights):
                total += value * weight
                out.append(total)
        return out


def prefix_xor(values):
        "أكس-أور تراكمي للبادئات."
        out = []
        current = 0
        for value in values:
                current ^= value
                out.append(current)
        return out


__all__ = [
        "prefix_sums", "range_sum", "count_range_sums_leq",
        "equilibrium_index", "weighted_prefix", "prefix_xor",
]
