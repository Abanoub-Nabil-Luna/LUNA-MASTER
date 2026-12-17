"""luna_rotate_matrix — تدوير المصفوفة.

تدوير وانعكاس ومحوّلات بسيطة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def rotate_clockwise(matrix):
        "تدوير 90 درجة مع عقارب الساعة (نسخة جديدة)."
        if not matrix:
                return []
        return [list(row) for row in zip(*matrix[::-1])]


def rotate_counterclockwise(matrix):
        "تدوير 90 درجة عكس عقارب الساعة."
        if not matrix:
                return []
        return [list(row) for row in zip(*matrix)][::-1]


def rotate_in_place(matrix):
        "تدوير 90 درجة مربعة في المكان (يعيد نفس المرجع)."
        size = len(matrix)
        if any(len(row) != size for row in matrix):
                raise ValueError("matrix must be square")
        for layer in range(size // 2):
                first = layer
                last = size - 1 - layer
                for i in range(first, last):
                        offset = i - first
                        top = matrix[first][i]
                        matrix[first][i] = matrix[last - offset][first]
                        matrix[last - offset][first] = matrix[last][last - offset]
                        matrix[last][last - offset] = matrix[i][last]
                        matrix[i][last] = top
        return matrix


def transpose(matrix):
        "منقول المصفوفة."
        if not matrix:
                return []
        return [list(row) for row in zip(*matrix)]


def flip_horizontal(matrix):
        "انعكاس أفقي (الصفوف مقلوبة)."
        return [list(row) for row in reversed(matrix)]


def flip_vertical(matrix):
        "انعكاس رأسي (الأعمدة مقلوبة)."
        return [list(reversed(row)) for row in matrix]


def rotate_180(matrix):
        "تدوير 180 درجة."
        return [list(reversed(row)) for row in reversed(matrix)]


__all__ = [
        "rotate_clockwise", "rotate_counterclockwise", "rotate_in_place",
        "transpose", "flip_horizontal", "flip_vertical", "rotate_180",
]
