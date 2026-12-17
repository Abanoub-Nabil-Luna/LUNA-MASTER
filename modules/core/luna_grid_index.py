"""luna_grid_index — فهرسة شبكة ثنائية الأبعاد: جوار ومسافات وحدود.

نقاط في صفوف وأعمدة مع عمليات جوار رباعية وثمانية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

FOUR_DIRECTIONS = ((0, 1), (0, -1), (1, 0), (-1, 0))
EIGHT_DIRECTIONS = FOUR_DIRECTIONS + ((1, 1), (1, -1), (-1, 1), (-1, -1))


def validate_point(point, rows, cols):
    "يتحقق من أن النقطة داخل الشبكة."
    if len(point) != 2:
        raise ValueError("point must be (row, col)")
    row, col = point
    if not (0 <= row < rows and 0 <= col < cols):
        raise ValueError("point out of grid: " + str(point))
    return (row, col)


def in_bounds(point, rows, cols):
    "هل النقطة داخل الحدود؟"
    row, col = point
    return 0 <= row < rows and 0 <= col < cols


def neighbors(point, rows, cols, diagonal=False):
    "جيران نقطة (رباعي أو ثماني) داخل الحدود."
    point = validate_point(point, rows, cols)
    directions = EIGHT_DIRECTIONS if diagonal else FOUR_DIRECTIONS
    out = []
    for dr, dc in directions:
        candidate = (point[0] + dr, point[1] + dc)
        if in_bounds(candidate, rows, cols):
            out.append(candidate)
    return out


def manhattan(a, b):
    "المسافة المانهاتنية."
    if len(a) != 2 or len(b) != 2:
        raise ValueError("points must be (row, col)")
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def chebyshev(a, b):
    "مسافة الشطرنج."
    if len(a) != 2 or len(b) != 2:
        raise ValueError("points must be (row, col)")
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def build_index(points, rows, cols):
    "يبني قاموس فهرسة: (صف، عمود) -> قيمة، مع تحقق الحدود."
    index = {}
    for point, value in points:
        index[validate_point(tuple(point), rows, cols)] = value
    return index


def lookup(index, point, default=None):
    "قيمة نقطة من الفهرس."
    return index.get(tuple(point), default)


def row_items(index, row):
    "كل عناصر صف معين مرتبة بالأعمدة."
    return sorted((p, v) for p, v in index.items() if p[0] == row)


def col_items(index, col):
    "كل عناصر عمود معين مرتبة بالصفوف."
    return sorted((p, v) for p, v in index.items() if p[1] == col)


def within_radius(index, center, radius, metric=manhattan):
    "كل العناصر داخل نصف قطر من مركز."
    center = tuple(center)
    out = []
    for point, value in index.items():
        if point == center:
            continue
        if metric(point, center) <= radius:
            out.append((point, value))
    return sorted(out)


def count_filled(index, rows, cols):
    "عدد الخلايا الممتلئة."
    for point in index:
        validate_point(point, rows, cols)
    return len(index)


def to_matrix(index, rows, cols, fill=None):
    "يحوّل الفهرس إلى مصفوفة صفوف."
    matrix = [[fill] * cols for _ in range(rows)]
    for point, value in index.items():
        row, col = validate_point(point, rows, cols)
        matrix[row][col] = value
    return matrix


def from_matrix(matrix):
    "يبني فهرسًا من مصفوفة (تتجاهل None)."
    index = {}
    for row, line in enumerate(matrix):
        for col, value in enumerate(line):
            if value is not None:
                index[(row, col)] = value
    return index


def flood_region(index, start, rows, cols, match=None):
    "منطقة متصلة تبدأ من نقطة (رباعية الجوار)."
    start = validate_point(tuple(start), rows, cols)
    target = index.get(start)
    match = match if match is not None else (lambda v: v == target)
    seen = {start}
    stack = [start]
    while stack:
        current = stack.pop()
        for nxt in neighbors(current, rows, cols):
            if nxt not in seen and match(index.get(nxt)):
                seen.add(nxt)
                stack.append(nxt)
    return sorted(seen)


__all__ = [
    "FOUR_DIRECTIONS", "EIGHT_DIRECTIONS", "validate_point", "in_bounds",
    "neighbors", "manhattan", "chebyshev", "build_index", "lookup",
    "row_items", "col_items", "within_radius", "count_filled",
    "to_matrix", "from_matrix", "flood_region",
]
