"""luna_matrix2d — عمليات مصفوفات ثنائية الأبعاد بلا مكتبات خارجية.

جمع، طرح، ضرب، منقول، محدد، آثار، هوية، طباعة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def _check_matrix(m):
    if not m:
        raise ValueError("empty matrix")
    width = len(m[0])
    if width == 0:
        raise ValueError("empty rows")
    for row in m:
        if len(row) != width:
            raise ValueError("ragged matrix")
    return len(m), width


def shape(m):
    "أبعاد المصفوفة (صفوف، أعمدة)."
    rows, cols = _check_matrix(m)
    return rows, cols


def zeros(rows, cols):
    "مصفوفة أصفار."
    if rows <= 0 or cols <= 0:
        raise ValueError("dimensions must be positive")
    return [[0.0] * cols for _ in range(rows)]


def identity(n):
    "مصفوفة هوية."
    if n <= 0:
        raise ValueError("n must be positive")
    return [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]


def add(a, b):
    "جمع عنصر بعنصر."
    ra, ca = shape(a)
    rb, cb = shape(b)
    if (ra, ca) != (rb, cb):
        raise ValueError("shape mismatch")
    return [[a[i][j] + b[i][j] for j in range(ca)] for i in range(ra)]


def sub(a, b):
    "طرح عنصر بعنصر."
    ra, ca = shape(a)
    rb, cb = shape(b)
    if (ra, ca) != (rb, cb):
        raise ValueError("shape mismatch")
    return [[a[i][j] - b[i][j] for j in range(ca)] for i in range(ra)]


def scale(m, factor):
    "ضرب قياسي."
    _check_matrix(m)
    return [[v * factor for v in row] for row in m]


def matmul(a, b):
    "ضرب مصفوفتين."
    ra, ca = shape(a)
    rb, cb = shape(b)
    if ca != rb:
        raise ValueError("inner dimensions mismatch")
    out = zeros(ra, cb)
    for i in range(ra):
        for k in range(ca):
            aik = a[i][k]
            if aik == 0:
                continue
            row_b = b[k]
            row_out = out[i]
            for j in range(cb):
                row_out[j] += aik * row_b[j]
    return out


def transpose(m):
    "منقول المصفوفة."
    rows, cols = _check_matrix(m)
    return [[m[i][j] for i in range(rows)] for j in range(cols)]


def determinant(m):
    "محدد مصفوفة مربعة (حتى 3x3 مباشرة، وأكبر بالتوسيع اللوراني المبسط)."
    rows, cols = _check_matrix(m)
    if rows != cols:
        raise ValueError("matrix must be square")
    n = rows
    if n == 1:
        return m[0][0]
    if n == 2:
        return m[0][0] * m[1][1] - m[0][1] * m[1][0]
    if n == 3:
        return (
            m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1])
            - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0])
            + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0])
        )
    det = 0.0
    for j in range(n):
        minor = [row[:j] + row[j + 1:] for row in m[1:]]
        sign = 1.0 if j % 2 == 0 else -1.0
        det += sign * m[0][j] * determinant(minor)
    return det


def trace(m):
    "أثر مصفوفة مربعة."
    rows, cols = _check_matrix(m)
    if rows != cols:
        raise ValueError("matrix must be square")
    return sum(m[i][i] for i in range(rows))


def row(m, i):
    "نسخة من صف."
    _check_matrix(m)
    return list(m[i])


def col(m, j):
    "نسخة من عمود."
    rows, _cols = _check_matrix(m)
    return [m[i][j] for i in range(rows)]


def flatten(m):
    "تسطيح صفوف المتتالية."
    _check_matrix(m)
    return [v for row in m for v in row]


def from_rows(rows_of_values, fill=0.0):
    "يبني مصفوفة من صفوف بطول غير متساوٍ بالحشو."
    if not rows_of_values:
        raise ValueError("no rows")
    width = max(len(r) for r in rows_of_values)
    return [[(row[j] if j < len(row) else fill) for j in range(width)] for row in rows_of_values]


def to_text(m, precision=2):
    "رندر نصي بمحاذاة بسيطة."
    _check_matrix(m)
    fmt = "{:." + str(precision) + "f}"
    lines = []
    for row in m:
        lines.append(" ".join(fmt.format(v) for v in row))
    return "\n".join(lines)


__all__ = [
    "shape", "zeros", "identity", "add", "sub", "scale", "matmul",
    "transpose", "determinant", "trace", "row", "col", "flatten",
    "from_rows", "to_text",
]
