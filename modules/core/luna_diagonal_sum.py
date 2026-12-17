"""luna_diagonal_sum — مجاميع الأقطار.

قطران ومضلع اختلاف. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def diagonal_sum(matrix):
        "مجموع القطرين (وسط الفردي مرة واحدة)."
        size = len(matrix)
        if any(len(row) != size for row in matrix):
                raise ValueError("matrix must be square")
        total = 0
        for index in range(size):
                total += matrix[index][index]
                other = size - 1 - index
                if other != index:
                        total += matrix[index][other]
        return total


def primary_diagonal(matrix):
        "قيم القطر الرئيسي."
        return [matrix[i][i] for i in range(min(len(matrix), len(matrix[0]) if matrix else 0))]


def anti_diagonal(matrix):
        "قيم القطر المعاكس."
        size = len(matrix)
        return [matrix[i][size - 1 - i] for i in range(size)]


def diagonal_difference(matrix):
        "الفرق المطلق بين مجموعي القطرين."
        size = len(matrix)
        left = sum(matrix[i][i] for i in range(size))
        right = sum(matrix[i][size - 1 - i] for i in range(size))
        return abs(left - right)


def diag_traverse(matrix):
        "عناصر القطر الرئيسي والمعاكس بالترتيب."
        return primary_diagonal(matrix) + anti_diagonal(matrix)


__all__ = [
        "diagonal_sum", "primary_diagonal", "anti_diagonal",
        "diagonal_difference", "diag_traverse",
]
