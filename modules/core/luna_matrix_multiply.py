"""luna_matrix_multiply — ضرب ومحوصل المصفوفات.

تحقق أبعاد وأدوات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def validate(matrix):
        "يتحقق من مستطيلية."
        if not matrix:
                raise ValueError("empty matrix")
        width = len(matrix[0])
        for row in matrix:
                if len(row) != width:
                        raise ValueError("ragged matrix")
        return len(matrix), width


def multiply(a, b):
        "يضرب مصفوفتين."
        rows_a, cols_a = validate(a)
        rows_b, cols_b = validate(b)
        if cols_a != rows_b:
                raise ValueError("dimension mismatch")
        columns_b = list(zip(*b))
        return [[sum(x * y for x, y in zip(row, column)) for column in columns_b] for row in a]


def identity(size):
        "مصفوفة وحدة."
        size = int(size)
        if size <= 0:
                raise ValueError("size must be positive")
        return [[1 if r == c else 0 for c in range(size)] for r in range(size)]


def power(matrix, exponent):
        "يرفع مصفوفة مربعة لقوة."
        rows, cols = validate(matrix)
        if rows != cols:
                raise ValueError("square matrix required")
        exponent = int(exponent)
        if exponent < 0:
                raise ValueError("negative exponent unsupported")
        result = identity(rows)
        base = [list(row) for row in matrix]
        while exponent:
                if exponent & 1:
                        result = multiply(result, base)
                base = multiply(base, base)
                exponent >>= 1
        return result


def trace(matrix):
        "أثر المصفوفة."
        rows, cols = validate(matrix)
        if rows != cols:
                raise ValueError("square matrix required")
        return sum(matrix[i][i] for i in range(rows))


def transpose(matrix):
        "منقول."
        rows, cols = validate(matrix)
        return [[matrix[r][c] for r in range(rows)] for c in range(cols)]


def scale(matrix, factor):
        "يضرب بعامل قياسي."
        validate(matrix)
        return [[value * factor for value in row] for row in matrix]


def add(a, b):
        "يجمع مصفوفتين."
        rows, cols = validate(a)
        validate(b)
        if (rows, cols) != (len(b), len(b[0])):
                raise ValueError("shape mismatch")
        return [[a[r][c] + b[r][c] for c in range(cols)] for r in range(rows)]


__all__ = ["validate", "multiply", "identity", "power", "trace", "transpose", "scale", "add"]
