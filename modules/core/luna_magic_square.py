"""luna_magic_square — المربع السحري.

فحص وبناء المربعات الغريبة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def magic_constant(n):
        "ثابت المربع السحري للرتبة n."
        n = int(n)
        if n <= 0:
                raise ValueError("n must be positive")
        return n * (n * n + 1) // 2


def is_magic_square(matrix):
        "هل المربع سحري (أرقام 1..n² ومجاميع متساوية)؟"
        size = len(matrix)
        if size == 0 or any(len(row) != size for row in matrix):
                return False
        flat = [int(v) for row in matrix for v in row]
        if sorted(flat) != list(range(1, size * size + 1)):
                return False
        target = magic_constant(size)
        for row in matrix:
                if sum(int(v) for v in row) != target:
                        return False
        for col in range(size):
                if sum(int(matrix[row][col]) for row in range(size)) != target:
                        return False
        if sum(int(matrix[i][i]) for i in range(size)) != target:
                return False
        if sum(int(matrix[i][size - 1 - i]) for i in range(size)) != target:
                return False
        return True


def build_odd_magic_square(n):
        "بناء مربع سحري لرتبة فردية بطريقة سيامية."
        n = int(n)
        if n <= 0 or n % 2 == 0:
                raise ValueError("n must be odd")
        matrix = [[0] * n for _ in range(n)]
        row = 0
        col = n // 2
        for value in range(1, n * n + 1):
                matrix[row][col] = value
                next_row = (row - 1) % n
                next_col = (col + 1) % n
                if matrix[next_row][next_col]:
                        row = (row + 1) % n
                else:
                        row, col = next_row, next_col
        return matrix


def doubly_even_magic_square(n):
        "مربع سحري لرتبة تقبل القسمة على 4."
        n = int(n)
        if n <= 0 or n % 4 != 0:
                raise ValueError("n must be multiple of 4")
        matrix = [[(row * n + col + 1) for col in range(n)] for row in range(n)]
        for row in range(n):
                for col in range(n):
                        in_corner = ((row % 4 in (0, 3)) and (col % 4 in (0, 3))) or \
                                    ((row % 4 in (1, 2)) and (col % 4 in (1, 2)))
                        if in_corner:
                                matrix[row][col] = n * n + 1 - matrix[row][col]
        return matrix


def check_sums(matrix):
        "مجاميع الصفوف والأعمدة والقطرين."
        size = len(matrix)
        rows = [sum(int(v) for v in row) for row in matrix]
        cols = [sum(int(matrix[row][col]) for row in range(size)) for col in range(size)]
        diag1 = sum(int(matrix[i][i]) for i in range(size))
        diag2 = sum(int(matrix[i][size - 1 - i]) for i in range(size))
        return {"rows": rows, "cols": cols, "diag1": diag1, "diag2": diag2}


__all__ = [
        "magic_constant", "is_magic_square", "build_odd_magic_square",
        "doubly_even_magic_square", "check_sums",
]
