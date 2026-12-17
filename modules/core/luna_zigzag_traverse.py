"""luna_zigzag_traverse — قراءة متعرجة للمصفوفات.

موجة وصاعدا وهبوطا وأعمدة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def validate(matrix):
    "يتحقق من الشكل."
    if not matrix:
        raise ValueError("empty matrix")
    width = len(matrix[0])
    for row in matrix:
        if len(row) != width:
            raise ValueError("ragged matrix")
    return len(matrix), width


def zigzag(matrix):
    "قراءة قطرية متعرجة."
    rows, cols = validate(matrix)
    out = []
    going_down = False
    for d in range(rows + cols - 1):
        if going_down:
            row = min(d, rows - 1)
            col = d - row
            while row >= 0 and col < cols:
                out.append(matrix[row][col])
                row -= 1
                col += 1
        else:
            col = min(d, cols - 1)
            row = d - col
            while col >= 0 and row < rows:
                out.append(matrix[row][col])
                row += 1
                col -= 1
        going_down = not going_down
    return out


def row_zigzag(matrix):
    "صفوف بالتناوب: يسار-يمين ثم يمين-يسار."
    rows, cols = validate(matrix)
    out = []
    for index, row in enumerate(matrix):
        out.extend(row if index % 2 == 0 else row[::-1])
    return out


def column_zigzag(matrix):
    "أعمدة بالتناوب."
    rows, cols = validate(matrix)
    out = []
    for col in range(cols):
        column = [matrix[row][col] for row in range(rows)]
        out.extend(column if col % 2 == 0 else column[::-1])
    return out


def boustrophedon_text(lines):
    "نصوص بالتناوب ليمينًا ويسارًا."
    out = []
    for index, line in enumerate(str(lines or "").splitlines()):
        out.append(line if index % 2 == 0 else line[::-1])
    return "\n".join(out)


def snake_indices(rows, cols):
    "مواضع القراءة الثعبانية."
    rows = int(rows)
    cols = int(cols)
    if rows < 0 or cols < 0:
        raise ValueError("bad dimensions")
    out = []
    for row in range(rows):
        if row % 2 == 0:
            out.extend((row, col) for col in range(cols))
        else:
            out.extend((row, col) for col in range(cols - 1, -1, -1))
    return out


def wave_columns(matrix):
    "موجة أعمدة صعودا وهبوطا."
    rows, cols = validate(matrix)
    out = []
    for col in range(cols):
        values = [matrix[row][col] for row in range(rows)]
        out.extend(values if col % 2 == 0 else values[::-1])
    return out


def anti_diagonal_sum(matrix, offset=0):
    "مجموع قطر مضاد بإزاحة."
    rows, cols = validate(matrix)
    offset = int(offset)
    total = 0
    found = False
    for row in range(rows):
        col = (rows - 1 - row) + offset
        if 0 <= col < cols:
            total += matrix[row][col]
            found = True
    if not found:
        raise ValueError("anti-diagonal out of range")
    return total


__all__ = [
    "validate", "zigzag", "row_zigzag", "column_zigzag",
    "boustrophedon_text", "snake_indices", "wave_columns",
    "anti_diagonal_sum",
]
