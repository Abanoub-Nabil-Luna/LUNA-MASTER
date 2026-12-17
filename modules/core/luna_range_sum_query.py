"""luna_range_sum_query — مجموع المدى.

هيكل استعلامات مجموع بمصفوفة بادئة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


class RangeSumQuery:
        "مجموع المدى الثابت عبر مصفوفة بادئة."

        def __init__(self, values):
                self.prefix = [0]
                running = 0
                for value in values:
                        running += value
                        self.prefix.append(running)

        def sum_range(self, left, right):
                "مجموع العناصر من left إلى right شاملًا."
                if left < 0 or right >= len(self.prefix) - 1 or left > right:
                        raise IndexError("bad range")
                return self.prefix[right + 1] - self.prefix[left]


class RangeSum2D:
        "مجموع مدى في مصفوفة ثنائية عبر مجاميع بادئة."

        def __init__(self, matrix):
                rows = len(matrix)
                cols = len(matrix[0]) if rows else 0
                self.prefix = [[0] * (cols + 1) for _ in range(rows + 1)]
                for i in range(rows):
                        for j in range(cols):
                                self.prefix[i + 1][j + 1] = (
                                        matrix[i][j]
                                        + self.prefix[i][j + 1]
                                        + self.prefix[i + 1][j]
                                        - self.prefix[i][j]
                                )
                self.rows = rows
                self.cols = cols

        def sum_region(self, r1, c1, r2, c2):
                "مجموع المستطيل الشامل للحدود."
                if not (0 <= r1 <= r2 < self.rows and 0 <= c1 <= c2 < self.cols):
                        raise IndexError("bad region")
                return (
                        self.prefix[r2 + 1][c2 + 1]
                        - self.prefix[r1][c2 + 1]
                        - self.prefix[r2 + 1][c1]
                        + self.prefix[r1][c1]
                )


def max_subarray_kadane(values):
        "أكبر مجموع متتابعة (كاداني)."
        best = float("-inf")
        current = 0
        for value in values:
                current = max(value, current + value)
                best = max(best, current)
        return best


def prefix_maxima(values):
        "القيمة القصوى للبادئات."
        out = []
        best = float("-inf")
        for value in values:
                best = max(best, value)
                out.append(best)
        return out


__all__ = [
        "RangeSumQuery", "RangeSum2D", "max_subarray_kadane", "prefix_maxima",
]
