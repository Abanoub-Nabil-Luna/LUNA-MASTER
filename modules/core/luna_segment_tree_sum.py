"""luna_segment_tree_sum — شجرة المقطوعات.

مجموع مدى وتحديث نقطة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


class SegmentTree:
        "شجرة مقطوعات للمجاميع."

        def __init__(self, values):
                self.n = len(values)
                self.tree = [0] * (4 * self.n) if self.n else []
                if self.n:
                        self._build(values, 1, 0, self.n - 1)

        def _build(self, values, node, left, right):
                if left == right:
                        self.tree[node] = values[left]
                        return
                mid = (left + right) // 2
                self._build(values, 2 * node, left, mid)
                self._build(values, 2 * node + 1, mid + 1, right)
                self.tree[node] = self.tree[2 * node] + self.tree[2 * node + 1]

        def update(self, index, value):
                "يحدّث عنصرًا واحدًا."
                if self.n == 0:
                        raise IndexError("empty tree")
                if not 0 <= index < self.n:
                        raise IndexError("index out of range")
                self._update(1, 0, self.n - 1, index, value)

        def _update(self, node, left, right, index, value):
                if left == right:
                        self.tree[node] = value
                        return
                mid = (left + right) // 2
                if index <= mid:
                        self._update(2 * node, left, mid, index, value)
                else:
                        self._update(2 * node + 1, mid + 1, right, index, value)
                self.tree[node] = self.tree[2 * node] + self.tree[2 * node + 1]

        def query(self, start, end):
                "مجموع المدى الشامل."
                if self.n == 0:
                        raise IndexError("empty tree")
                if not (0 <= start <= end < self.n):
                        raise IndexError("bad range")
                return self._query(1, 0, self.n - 1, start, end)

        def _query(self, node, left, right, start, end):
                if start <= left and right <= end:
                        return self.tree[node]
                mid = (left + right) // 2
                total = 0
                if start <= mid:
                        total += self._query(2 * node, left, mid, start, end)
                if end > mid:
                        total += self._query(2 * node + 1, mid + 1, right, start, end)
                return total


def range_sum_bruteforce(values, start, end):
        "مجموع مدى مباشر (للمقارنة)."
        return sum(values[start:end + 1])


def build_from_diff(values):
        "يبني مصفوفة فروق لتحديثات المدى."
        if not values:
                return []
        diff = [values[0]]
        for i in range(1, len(values)):
                diff.append(values[i] - values[i - 1])
        return diff


def apply_range_add(diff, start, end, delta):
        "يضيف دلتا لمدى عبر مصفوفة الفروق."
        diff = list(diff)
        if not diff:
                raise ValueError("empty diff")
        if not (0 <= start <= end < len(diff)):
                raise IndexError("bad range")
        diff[start] += delta
        if end + 1 < len(diff):
                diff[end + 1] -= delta
        return diff


__all__ = [
        "SegmentTree", "range_sum_bruteforce", "build_from_diff", "apply_range_add",
]
