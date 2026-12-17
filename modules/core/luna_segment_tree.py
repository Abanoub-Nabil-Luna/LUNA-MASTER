"""luna_segment_tree — شجرة مقاطع للمجاميع.

بناء واستعلام وتحديث. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


class SegmentTree:
        "شجرة مقاطع لمجموع مدى."

        def __init__(self, values):
                self.size = len(values)
                if self.size == 0:
                        raise ValueError("empty values")
                self._tree = [0] * (4 * self.size)
                self._build(list(values), 1, 0, self.size - 1)

        def _build(self, values, node, left, right):
                if left == right:
                        self._tree[node] = values[left]
                        return
                middle = (left + right) // 2
                self._build(values, 2 * node, left, middle)
                self._build(values, 2 * node + 1, middle + 1, right)
                self._tree[node] = self._tree[2 * node] + self._tree[2 * node + 1]

        def update(self, index, value):
                "يحدّث عنصرًا."
                if not (0 <= index < self.size):
                        raise IndexError("index out of range")
                self._update(1, 0, self.size - 1, index, value)

        def _update(self, node, left, right, index, value):
                if left == right:
                        self._tree[node] = value
                        return
                middle = (left + right) // 2
                if index <= middle:
                        self._update(2 * node, left, middle, index, value)
                else:
                        self._update(2 * node + 1, middle + 1, right, index, value)
                self._tree[node] = self._tree[2 * node] + self._tree[2 * node + 1]

        def range_sum(self, start, end):
                "مجموع مدى شامل."
                if not (0 <= start <= end < self.size):
                        raise IndexError("bad range")
                return self._query(1, 0, self.size - 1, start, end)

        def _query(self, node, left, right, start, end):
                if start <= left and right <= end:
                        return self._tree[node]
                middle = (left + right) // 2
                total = 0
                if start <= middle:
                        total += self._query(2 * node, left, middle, start, end)
                if end > middle:
                        total += self._query(2 * node + 1, middle + 1, right, start, end)
                return total


def build_sum_tree(values):
        "اختصار للبناء."
        return SegmentTree(values)


def range_max_naive(values, start, end):
        "أقصى مدى بطريقة مباشرة (للمقارنة)."
        if start > end or end >= len(values) or start < 0:
                raise IndexError("bad range")
        return max(values[start:end + 1])


__all__ = ["SegmentTree", "build_sum_tree", "range_max_naive"]
