"""luna_fenwick_tree_sum — شجرة فينويك.

مجموع بادئ وتحديث نقطة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


class FenwickTree:
        "شجرة فينويك (BIT) للمجاميع، 1-مفهرسة داخليًا."

        def __init__(self, values):
                self.n = len(values)
                self.tree = [0] * (self.n + 1)
                for index, value in enumerate(values, start=1):
                        self.add(index, value)

        def add(self, index, delta):
                "يضيف دلتا للموضع index (1-مفهرس)."
                if not 1 <= index <= self.n:
                        raise IndexError("index out of range")
                while index <= self.n:
                        self.tree[index] += delta
                        index += index & (-index)

        def prefix_sum(self, index):
                "مجموع البادئة حتى index (1-مفهرس)."
                if not 0 <= index <= self.n:
                        raise IndexError("index out of range")
                total = 0
                while index > 0:
                        total += self.tree[index]
                        index -= index & (-index)
                return total

        def range_sum(self, left, right):
                "مجموع المدى الشامل (1-مفهرس)."
                if not (1 <= left <= right <= self.n):
                        raise IndexError("bad range")
                return self.prefix_sum(right) - self.prefix_sum(left - 1)


def lowbit(value):
        "أقل بت مضبوط."
        value = int(value)
        if value <= 0:
                raise ValueError("must be positive")
        return value & (-value)


def count_inversions_bit(values):
        "عدد الانعكاسات عبر BIT (قيم صغيرة)."
        if not values:
                return 0
        sorted_unique = sorted(set(values))
        rank = {value: i + 1 for i, value in enumerate(sorted_unique)}
        bit = FenwickTree([0] * len(sorted_unique))
        inversions = 0
        for value in reversed(values):
                r = rank[value]
                inversions += bit.prefix_sum(r - 1)
                bit.add(r, 1)
        return inversions


def zeros_tree(n):
        "شجرة أصفار بطول n."
        return FenwickTree([0] * n)


__all__ = ["FenwickTree", "lowbit", "count_inversions_bit", "zeros_tree"]
