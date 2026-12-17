"""luna_pascal_triangle — مثلث باسكال.

صفوف المثلث ومعاملات الثنائي. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def pascal_row(n):
        "صف n من مثلث باسكال (من الصفر)."
        n = int(n)
        if n < 0:
                raise ValueError("n must be non-negative")
        row = [1]
        for index in range(1, n + 1):
                row.append(row[-1] * (n - index + 1) // index)
        return row


def pascal_triangle(rows):
        "أول rows صفوف من المثلث."
        rows = int(rows)
        if rows < 0:
                raise ValueError("rows must be non-negative")
        return [pascal_row(index) for index in range(rows)]


def binomial(n, k):
        "معامل الثنائي C(n, k)."
        n = int(n)
        k = int(k)
        if k < 0 or n < 0 or k > n:
                return 0
        result = 1
        for index in range(min(k, n - k)):
                result = result * (n - index) // (index + 1)
        return result


def binomial_coefficients(powers):
        "معاملات (a+b)^n."
        powers = int(powers)
        if powers < 0:
                raise ValueError("powers must be non-negative")
        return pascal_row(powers)


def lattice_paths(n, k):
        "مسارات شبكة بيمين/أسفل في مستطيل n×k."
        return binomial(n + k, n)


__all__ = [
        "pascal_row", "pascal_triangle", "binomial",
        "binomial_coefficients", "lattice_paths",
]
