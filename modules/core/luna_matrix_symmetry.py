"""luna_matrix_symmetry — تناظر المصفوفات.

فحص أنواع التناظر. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def is_square(matrix):
        "هل المصفوفة مربعة؟"
        return bool(matrix) and all(len(row) == len(matrix) for row in matrix)


def is_symmetric(matrix):
        "تناظر حول القطر الرئيسي."
        if not is_square(matrix):
                return False
        n = len(matrix)
        return all(matrix[i][j] == matrix[j][i] for i in range(n) for j in range(n))


def is_skew_symmetric(matrix):
        "تناظر معاكس: A^T = -A."
        if not is_square(matrix):
                return False
        n = len(matrix)
        return all(matrix[i][i] == 0 and matrix[i][j] == -matrix[j][i]
                   for i in range(n) for j in range(n))


def is_diagonal(matrix):
        "هل كل العناصر خارج القطر صفرية؟"
        if not is_square(matrix):
                return False
        n = len(matrix)
        return all(matrix[i][j] == 0 for i in range(n) for j in range(n) if i != j)


def is_identity(matrix):
        "هل هي مصفوفة الوحدة؟"
        if not is_square(matrix):
                return False
        n = len(matrix)
        return all(
                (matrix[i][j] == 1 if i == j else matrix[i][j] == 0)
                for i in range(n) for j in range(n)
        )


def transpose(matrix):
        "نقل المصفوفة."
        return [list(row) for row in zip(*matrix)] if matrix else []


def trace(matrix):
        "أثر المصفوفة المربعة."
        if not is_square(matrix):
                raise ValueError("not square")
        return sum(matrix[i][i] for i in range(len(matrix)))


__all__ = [
        "is_square", "is_symmetric", "is_skew_symmetric", "is_diagonal",
        "is_identity", "transpose", "trace",
]
