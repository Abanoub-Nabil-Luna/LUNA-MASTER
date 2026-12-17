"""luna_sparse_table_min — جدول خفيف للأدنى.

استعلامات أدنى مدى ثابتة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def build_log_table(n):
        "جدول لوغاريتمات حتى n."
        if n < 0:
                raise ValueError("negative n")
        logs = [0] * (n + 1)
        for i in range(2, n + 1):
                logs[i] = logs[i // 2] + 1
        return logs


class SparseTable:
        "جدول خفيف لاستعلام الأدنى."

        def __init__(self, values):
            self.values = list(values)
            self.n = len(self.values)
            self.logs = build_log_table(self.n) if self.n else []
            self.table = []
            if self.n:
                self.table.append(list(self.values))
                k = 1
                while (1 << k) <= self.n:
                        level = []
                        for i in range(self.n - (1 << k) + 1):
                                level.append(min(
                                        self.table[k - 1][i],
                                        self.table[k - 1][i + (1 << (k - 1))],
                                ))
                        self.table.append(level)
                        k += 1

        def query(self, left, right):
                "أدنى المدى الشامل (0-مفهرس)."
                if self.n == 0:
                        raise IndexError("empty table")
                if not (0 <= left <= right < self.n):
                        raise IndexError("bad range")
                length = right - left + 1
                k = self.logs[length]
                return min(self.table[k][left], self.table[k][right - (1 << k) + 1])


def rmq_bruteforce(values, left, right):
        "أدنى مدى مباشر."
        return min(values[left:right + 1])


def max_sparse_query(values, left, right):
        "أقصى المدى (بترتيب مباشر)."
        return max(values[left:right + 1])


__all__ = [
        "SparseTable", "build_log_table", "rmq_bruteforce", "max_sparse_query",
]
