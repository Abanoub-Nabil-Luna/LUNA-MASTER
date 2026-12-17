"""luna_matrix_rotate — دوران وانعكاس المصفوفات.

90 و180 و270 درجة وانعكاسات. مكتبة قياسية فقط.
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


def rotate_90_cw(matrix):
    "دوران ربع عقارب الساعة."
    validate(matrix)
    return [list(row) for row in zip(*matrix[::-1])]


def rotate_90_ccw(matrix):
    "دوران عكس عقارب الساعة."
    validate(matrix)
    return [list(row) for row in zip(*matrix)][::-1]


def rotate_180(matrix):
    "دوران نصف دورة."
    validate(matrix)
    return [row[::-1] for row in matrix[::-1]]


def rotate(matrix, times):
    "يدور 90 درجة بعدد مرات."
    times = int(times) % 4
    out = [list(row) for row in matrix]
    for _ in range(times):
        out = rotate_90_cw(out)
    return out


def flip_horizontal(matrix):
    "انعكاس أفقي (يسار-يمين)."
    validate(matrix)
    return [row[::-1] for row in matrix]


def flip_vertical(matrix):
    "انعكاس رأسي (أعلى-أسفل)."
    validate(matrix)
    return [list(row) for row in matrix[::-1]]


def transpose(matrix):
    "منقول."
    rows, cols = validate(matrix)
    return [[matrix[r][c] for r in range(rows)] for c in range(cols)]


def spiral_order(matrix):
    "قراءة حلزونية."
    rows, cols = validate(matrix)
    out = []
    top = 0
    bottom = rows - 1
    left = 0
    right = cols - 1
    while top <= bottom and left <= right:
        for col in range(left, right + 1):
            out.append(matrix[top][col])
        top += 1
        for row in range(top, bottom + 1):
            out.append(matrix[row][right])
        right -= 1
        if top <= bottom:
            for col in range(right, left - 1, -1):
                out.append(matrix[bottom][col])
            bottom -= 1
        if left <= right:
            for row in range(bottom, top - 1, -1):
                out.append(matrix[row][left])
            left += 1
    return out


def diagonal_order(matrix):
    "قراءة قطريًا (بدايات الحواف)."
    rows, cols = validate(matrix)
    out = []
    for start in range(rows + cols - 1):
        diagonal = []
        row = start if start < rows else rows - 1
        col = start - row
        while row >= 0 and col < cols:
            diagonal.append(matrix[row][col])
            row -= 1
            col += 1
        out.append(diagonal)
    return out


def sub_matrix(matrix, row_start, row_end, col_start, col_end):
    "مصفوفة فرعية بحدود شاملة."
    rows, cols = validate(matrix)
    if not (0 <= row_start <= row_end < rows and 0 <= col_start <= col_end < cols):
        raise ValueError("bad sub-matrix bounds")
    return [row[col_start:col_end + 1] for row in matrix[row_start:row_end + 1]]


def borders(matrix):
    "عناصر الإطار بترتيب الساعة."
    rows, cols = validate(matrix)
    if rows == 1:
        return list(matrix[0])
    if cols == 1:
        return [row[0] for row in matrix]
    top = list(matrix[0])
    right = [row[-1] for row in matrix[1:-1]]
    bottom = list(matrix[-1])[::-1]
    left = [row[0] for row in matrix[1:-1]][::-1]
    return top + right + bottom + left


def is_rotation_of(a, b):
    "هل b دوران لـ a؟"
    validate(a)
    validate(b)
    if len(a) != len(b) or len(a[0]) != len(b[0]):
        return False
    for times in range(4):
        if rotate(a, times) == [list(row) for row in b]:
            return True
    return False


__all__ = [
    "validate", "rotate_90_cw", "rotate_90_ccw", "rotate_180", "rotate",
    "flip_horizontal", "flip_vertical", "transpose", "spiral_order",
    "diagonal_order", "sub_matrix", "borders", "is_rotation_of",
]
