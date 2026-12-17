"""luna_sparse_table — جدول متناثر للاستعلامات.

أقصى مجال ثابت للاستعلامات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations
from math import log2


class SparseTable:
        "استعلام min/max/gcd على مجالات بثابت O(1) بعد بناء O(n log n)."

        def __init__(self, values, op="min"):
                if op not in ("min", "max", "gcd"):
                        raise ValueError("op must be min/max/gcd")
                self._op = op
                self._values = list(values)
                size = len(self._values)
                self._levels = [0] * (size + 1) if size else []
                for index in range(2, size + 1):
                        self._levels[index] = self._levels[index // 2] + 1
                self._table = []
                if size:
                        self._table.append(list(self._values))
                        level = 1
                        while (1 << level) <= size:
                                row = []
                                for start in range(size - (1 << level) + 1):
                                        left = self._table[level - 1][start]
                                        right = self._table[level - 1][start + (1 << (level - 1))]
                                        row.append(self._merge(left, right))
                                self._table.append(row)
                                level += 1

        def _merge(self, left, right):
                if self._op == "min":
                        return min(left, right)
                if self._op == "max":
                        return max(left, right)
                from math import gcd
                return gcd(left, right)

        def query(self, left, right):
                "استعلام المجال [left, right] شامل."
                size = len(self._values)
                if not (0 <= left <= right < size):
                        raise IndexError("bad range")
                span = right - left + 1
                level = self._levels[span] if span < len(self._levels) else int(log2(span))
                return self._merge(
                        self._table[level][left],
                        self._table[level][right - (1 << level) + 1],
                )

        def __len__(self):
                return len(self._values)


def range_min(values, queries):
        "دُفعة استعلامات min على مجالات."
        table = SparseTable(values, op="min")
        return [table.query(left, right) for left, right in queries]


def range_max(values, queries):
        "دُفعة استعلامات max."
        table = SparseTable(values, op="max")
        return [table.query(left, right) for left, right in queries]


__all__ = ["SparseTable", "range_min", "range_max"]
