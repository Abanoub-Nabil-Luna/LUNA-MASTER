"""luna_matrix_determinant — محدد ومقلوب 2x2 و3x3.

حل مباشر صغير. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def determinant_2x2(matrix):
        "محدد مصفوفة 2x2."
        if len(matrix) != 2 or any(len(row) != 2 for row in matrix):
                raise ValueError("2x2 matrix required")
        return matrix[0][0] * matrix[1][1] - matrix[0][1] * matrix[1][0]


def determinant_3x3(matrix):
        "محدد مصفوفة 3x3 بقاعدة ساروس."
        if len(matrix) != 3 or any(len(row) != 3 for row in matrix):
                raise ValueError("3x3 matrix required")
        a, b, c = matrix[0]
        d, e, f = matrix[1]
        g, h, i = matrix[2]
        return a * (e * i - f * h) - b * (d * i - f * g) + c * (d * h - e * g)


def minor(matrix, row, col):
        "صغر عنصر بحذف صف وعمود."
        return [
                [value for index, value in enumerate(r) if index != col]
                for index, r in enumerate(matrix)
                if index != row
        ]


def inverse_2x2(matrix):
        "مقلوب مصفوفة 2x2."
        det = determinant_2x2(matrix)
        if det == 0:
                raise ValueError("singular matrix")
        a, b = matrix[0]
        c, d = matrix[1]
        factor = 1.0 / det
        return [[d * factor, -b * factor], [-c * factor, a * factor]]


def is_singular_2x2(matrix):
        "هل المفردة (محدد = 0)؟"
        return determinant_2x2(matrix) == 0


def solve_2x2(a, b):
        "يحل نظام معادلتين بصيغة مصفوفية."
        det = determinant_2x2(a)
        if det == 0:
                raise ValueError("no unique solution")
        x0 = (b[0] * a[1][1] - b[1] * a[0][1]) / det
        x1 = (b[1] * a[0][0] - b[0] * a[1][0]) / det
        return [x0, x1]


__all__ = ["determinant_2x2", "determinant_3x3", "minor", "inverse_2x2", "is_singular_2x2", "solve_2x2"]
