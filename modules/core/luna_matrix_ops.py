"""luna_matrix_ops — عمليات مصفوفات صغيرة بقوائم.

جمع وضرب ومنقلب ومحدد 2x2/3x3. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def validate(matrix):
    "يتحقق من مستطيلية المصفوفة وعددية العناصر."
    if not matrix or not matrix[0]:
        raise ValueError("empty matrix")
    width = len(matrix[0])
    for row in matrix:
        if len(row) != width:
            raise ValueError("ragged matrix")
        for cell in row:
            if not isinstance(cell, (int, float)) or isinstance(cell, bool):
                raise ValueError("non-numeric cell: " + str(cell))
    return len(matrix), width


def zeros(rows, cols):
    "مصفوفة أصفار."
    if rows <= 0 or cols <= 0:
        raise ValueError("bad dimensions")
    return [[0] * cols for _ in range(rows)]


def identity(size):
    "مصفوفة وحدة."
    if size <= 0:
        raise ValueError("bad size")
    return [[1 if i == j else 0 for j in range(size)] for i in range(size)]


def transpose(matrix):
    "منقول المصفوفة."
    rows, cols = validate(matrix)
    return [[matrix[r][c] for r in range(rows)] for c in range(cols)]


def add(a, b):
    "جمع مصفوفتين متطابقتي البعد."
    rows, cols = validate(a)
    rows_b, cols_b = validate(b)
    if (rows, cols) != (rows_b, cols_b):
        raise ValueError("dimension mismatch")
    return [[a[r][c] + b[r][c] for c in range(cols)] for r in range(rows)]


def scale(matrix, factor):
    "ضرب عددي."
    rows, cols = validate(matrix)
    factor = float(factor)
    return [[matrix[r][c] * factor for c in range(cols)] for r in range(rows)]


def multiply(a, b):
    "ضرب مصفوفتين."
    rows_a, cols_a = validate(a)
    rows_b, cols_b = validate(b)
    if cols_a != rows_b:
        raise ValueError("inner dimensions differ")
    result = zeros(rows_a, cols_b)
    for r in range(rows_a):
        for c in range(cols_b):
            total = 0
            for k in range(cols_a):
                total += a[r][k] * b[k][c]
            result[r][c] = total
    return result


def determinant(matrix):
    "محدد مربع 2x2 أو 3x3."
    rows, cols = validate(matrix)
    if rows != cols:
        raise ValueError("needs square matrix")
    if rows == 2:
        return matrix[0][0] * matrix[1][1] - matrix[0][1] * matrix[1][0]
    if rows == 3:
        return (matrix[0][0] * (matrix[1][1] * matrix[2][2] - matrix[1][2] * matrix[2][1])
                - matrix[0][1] * (matrix[1][0] * matrix[2][2] - matrix[1][2] * matrix[2][0])
                + matrix[0][2] * (matrix[1][0] * matrix[2][1] - matrix[1][1] * matrix[2][0]))
    raise ValueError("only 2x2 and 3x3 supported")


def trace(matrix):
    "أثر مربع."
    rows, cols = validate(matrix)
    if rows != cols:
        raise ValueError("needs square matrix")
    return sum(matrix[i][i] for i in range(rows))


def row_vector(matrix, index):
    "صف نسخة."
    rows, _ = validate(matrix)
    if not 0 <= int(index) < rows:
        raise ValueError("bad row index")
    return list(matrix[int(index)])


def col_vector(matrix, index):
    "عمود نسخة."
    _, cols = validate(matrix)
    if not 0 <= int(index) < cols:
        raise ValueError("bad col index")
    return [row[int(index)] for row in matrix]


def equals(a, b, tolerance=None):
    "مقارنة مع تسامح اختياري للفواصل."
    rows_a, cols_a = validate(a)
    rows_b, cols_b = validate(b)
    if (rows_a, cols_a) != (rows_b, cols_b):
        return False
    for r in range(rows_a):
        for c in range(cols_a):
            if tolerance is None:
                if a[r][c] != b[r][c]:
                    return False
            elif abs(a[r][c] - b[r][c]) > tolerance:
                return False
    return True


def flatten(matrix):
    "تسطيح صفًا صفًا."
    rows, _ = validate(matrix)
    return [cell for row in matrix for cell in row]


def from_flat(flat, cols):
    "يبني مصفوفة من قائمة مسطحة."
    flat = list(flat)
    cols = int(cols)
    if cols <= 0 or len(flat) % cols != 0:
        raise ValueError("flat length not divisible")
    rows = len(flat) // cols
    return [flat[r * cols:(r + 1) * cols] for r in range(rows)]


__all__ = [
    "validate", "zeros", "identity", "transpose", "add", "scale",
    "multiply", "determinant", "trace", "row_vector", "col_vector",
    "equals", "flatten", "from_flat",
]
