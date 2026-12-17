"""luna_fenwick_tree — شجرة فينويك (BIT).

بادئات وتحديثات لوغاريتمية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


class FenwickTree:
        "شجرة مفهرسة ثنائية لمجموع البادئات."

        def __init__(self, values):
                self.size = len(values)
                if self.size == 0:
                        raise ValueError("empty values")
                self._tree = [0] * (self.size + 1)
                for index, value in enumerate(values, start=1):
                        self._tree[index] += value
                        parent = index + (index & -index)
                        if parent <= self.size:
                                self._tree[parent] += self._tree[index]

        def add(self, index, delta):
                "يزيد العنصر بفهرس 0-based."
                index += 1
                if not (1 <= index <= self.size):
                        raise IndexError("index out of range")
                while index <= self.size:
                        self._tree[index] += delta
                        index += index & -index

        def prefix_sum(self, count):
                "مجموع أول count عنصر."
                count = int(count)
                if count < 0 or count > self.size:
                        raise IndexError("bad count")
                total = 0
                while count > 0:
                        total += self._tree[count]
                        count -= count & -count
                return total

        def range_sum(self, start, end):
                "مجموع مدى شامل 0-based."
                if start > end or end >= self.size or start < 0:
                        raise IndexError("bad range")
                return self.prefix_sum(end + 1) - self.prefix_sum(start)

        def total(self):
                "المجموع الكلي."
                return self.prefix_sum(self.size)


def inversion_count_fenwick(values):
        "عدد الانعكاسات بشجرة فينويك."
        values = list(values)
        if not values:
                return 0
        ranked = {value: rank + 1 for rank, value in enumerate(sorted(set(values)))}
        tree = FenwickTree([0] * len(ranked))
        inversions = 0
        for value in reversed(values):
                rank = ranked[value]
                inversions += tree.prefix_sum(rank - 1)
                tree.add(rank - 1, 1)
        return inversions


def kth_prefix(tree, target):
        "أصغر فهرسprefix ≥ هدف (بحث ثنائي على الشجرة)."
        low = 0
        high = tree.size
        while low < high:
                middle = (low + high) // 2
                if tree.prefix_sum(middle + 1) >= target:
                        high = middle
                else:
                        low = middle + 1
        return low if low < tree.size else None


__all__ = ["FenwickTree", "inversion_count_fenwick", "kth_prefix"]
