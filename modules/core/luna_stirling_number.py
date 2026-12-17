"""luna_stirling_number — أعداد ستيرلينغ.

النوع الأول الموقّع وغير الموقّع. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def stirling_first_unsigned(n, k):
        "ستيرلينغ الأول غير الموقّع: دورات n عنصر إلى k دورة."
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
                        table[i][j] = (i - 1) * table[i - 1][j] + table[i - 1][j - 1]
        return table[n][k]


def stirling_first_signed(n, k):
        "ستيرلينغ الأول الموقّع."
        sign = 1 if (n - k) % 2 == 0 else -1
        return sign * stirling_first_unsigned(n, k)


def unsigned_row(n):
        "صف كامل من أعداد ستيرلينغ الأول غير الموقّعة."
        n = int(n)
        if n < 0:
                raise ValueError("n must be non-negative")
        return [stirling_first_unsigned(n, k) for k in range(n + 1)]


def signed_row(n):
        "صف كامل من أعداد ستيرلينغ الأول الموقّعة."
        return [stirling_first_signed(n, k) for k in range(int(n) + 1)]


def factorial_falls(n):
        "أعداد السقوط n×(n-1)×... مقارنة بالصف."
        n = int(n)
        if n < 0:
                raise ValueError("n must be non-negative")
        return [stirling_first_unsigned(n, 1)]


def cycles_in_permutation(perm):
        "عدد الدورات في تبديل معين (قائمة 1..n)."
        perm = [int(p) for p in perm]
        size = len(perm)
        seen = [False] * size
        cycles = 0
        for start in range(size):
                if not seen[start]:
                        cycles += 1
                        current = start
                        while not seen[current]:
                                seen[current] = True
                                current = perm[current] - 1
        return cycles


__all__ = [
        "stirling_first_unsigned", "stirling_first_signed",
        "unsigned_row", "signed_row", "factorial_falls",
        "cycles_in_permutation",
]
