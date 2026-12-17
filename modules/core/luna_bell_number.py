"""luna_bell_number — أعداد بِل.

تقسيمات المجموعات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def bell_number(n):
        "عدد بِل: تقسيمات مجموعة من n عنصرًا."
        n = int(n)
        if n < 0:
                raise ValueError("n must be non-negative")
        if n == 0:
                return 1
        row = [1]
        for _ in range(1, n):
                new_row = [row[-1]]
                for value in row:
                        new_row.append(new_row[-1] + value)
                row = new_row
        return row[0]


def bell_sequence(count):
        "أول count أعداد بِل."
        count = int(count)
        if count < 0:
                raise ValueError("count must be non-negative")
        return [bell_number(index) for index in range(count)]


def stirling_second(n, k):
        "عدد تقسيمات n عنصرًا إلى k مجموعة غير فارغة."
        n = int(n)
        k = int(k)
        if n < 0 or k < 0:
                raise ValueError("values must be non-negative")
        if k == 0:
                return 1 if n == 0 else 0
        if k > n:
                return 0
        table = [[0] * (k + 1) for _ in range(n + 1)]
        table[0][0] = 1
        for i in range(1, n + 1):
                for j in range(1, min(i, k) + 1):
                        table[i][j] = j * table[i - 1][j] + table[i - 1][j - 1]
        return table[n][k]


def partitions_of_size(n):
        "عدد تقسيمات كل حجم من 1 إلى n."
        n = int(n)
        if n < 0:
                raise ValueError("n must be non-negative")
        return [stirling_second(n, k) for k in range(1, n + 1)]


def bell_via_stirling(n):
        "عدد بِل كمجموع أعداد ستيرلينغ."
        n = int(n)
        if n < 0:
                raise ValueError("n must be non-negative")
        return sum(stirling_second(n, k) for k in range(n + 1))


__all__ = [
        "bell_number", "bell_sequence", "stirling_second",
        "partitions_of_size", "bell_via_stirling",
]
