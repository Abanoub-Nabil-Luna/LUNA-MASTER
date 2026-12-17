"""luna_polygon_area — مساحة مضلع بطريقة الحذاء، مركز الكتلة، والاحتواء.

يدعم المضلعات البسيطة (غير المتقاطعة) وأي اتجاه للنقاط.
مكتبة قياسية فقط، بلا اعتماديات. جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def shoelace(points):
    "مساحة موقعة بطريقة الحذاء (سالبة للاتجاه عقارب الساعة)."
    if len(points) < 3:
        raise ValueError("polygon needs at least 3 points")
    total = 0.0
    n = len(points)
    for i in range(n):
        x1, y1 = points[i]
        x2, y2 = points[(i + 1) % n]
        total += x1 * y2 - x2 * y1
    return total / 2.0


def area(points):
    "القيمة المطلقة للمساحة."
    return abs(shoelace(points))


def centroid(points):
    "مركز كتلة مضلع."
    if len(points) < 3:
        raise ValueError("polygon needs at least 3 points")
    a6 = shoelace(points) * 6.0
    if a6 == 0:
        raise ValueError("degenerate polygon (zero area)")
    cx = 0.0
    cy = 0.0
    n = len(points)
    for i in range(n):
        x1, y1 = points[i]
        x2, y2 = points[(i + 1) % n]
        cross = x1 * y2 - x2 * y1
        cx += (x1 + x2) * cross
        cy += (y1 + y2) * cross
    return (cx / a6, cy / a6)


def is_clockwise(points):
    "هل النقاط باتجاه عقارب الساعة؟"
    return shoelace(points) < 0


def ensure_counterclockwise(points):
    "يرجع النقاط عكس عقارب الساعة دائمًا."
    if is_clockwise(points):
        return list(reversed(points))
    return list(points)


def point_in_polygon(point, points):
    "خوارزمية شعاع نصفية لاختبار الاحتواء."
    px, py = point
    inside = False
    n = len(points)
    for i in range(n):
        x1, y1 = points[i]
        x2, y2 = points[(i + 1) % n]
        if (y1 > py) != (y2 > py):
            x_cross = x1 + (py - y1) * (x2 - x1) / (y2 - y1)
            if px < x_cross:
                inside = not inside
    return inside


def perimeter(points):
    "محيط المضلع."
    if len(points) < 2:
        raise ValueError("need at least 2 points")
    total = 0.0
    n = len(points)
    for i in range(n):
        x1, y1 = points[i]
        x2, y2 = points[(i + 1) % n]
        total += ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5
    return total


def translate(points, dx, dy):
    "إزاحة كل النقاط."
    return [(x + dx, y + dy) for x, y in points]


def scale_about_origin(points, factor):
    "تكبير/تصغير حول نقطة الأصل."
    if factor < 0:
        raise ValueError("factor must be >= 0")
    return [(x * factor, y * factor) for x, y in points]


def regular_polygon_vertices(center, radius, sides, rotation_deg=0.0):
    "نقاط مضلع منتظم."
    import math as _math
    if sides < 3:
        raise ValueError("sides must be >= 3")
    if radius <= 0:
        raise ValueError("radius must be > 0")
    out = []
    for i in range(sides):
        angle = _math.radians(rotation_deg + 360.0 * i / sides)
        out.append((center[0] + radius * _math.cos(angle), center[1] + radius * _math.sin(angle)))
    return out


__all__ = [
    "shoelace", "area", "centroid", "is_clockwise", "ensure_counterclockwise",
    "point_in_polygon", "perimeter", "translate", "scale_about_origin",
    "regular_polygon_vertices",
]
