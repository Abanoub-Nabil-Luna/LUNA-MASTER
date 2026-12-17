"""luna_geometry2d — هندسة مستوية: نقاط، مستطيلات، دوائر، مسافات، تقاطعات.

أنواع بسيطة كصفوف tuple مع دوال نقية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import math as _math


def distance(a, b):
    "المسافة بين نقطتين."
    return _math.hypot(b[0] - a[0], b[1] - a[1])


def midpoint(a, b):
    "منتصف القطعة."
    return ((a[0] + b[0]) / 2.0, (a[1] + b[1]) / 2.0)


def lerp_point(a, b, t):
    "نقطة عند نسبة t على القطعة."
    if not 0 <= t <= 1:
        raise ValueError("t must be in [0,1]")
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def slope_intercept(a, b):
    "ميل ومقطع مستقيم يمر بنقطتين؛ خط عمودي يرفع خطأ."
    if a[0] == b[0]:
        raise ValueError("vertical line has no slope")
    m = (b[1] - a[1]) / (b[0] - a[0])
    return m, a[1] - m * a[0]


def line_distance(point, a, b):
    "بعد نقطة عن مستقيم يمر بنقطتين."
    num = abs((b[1] - a[1]) * point[0] - (b[0] - a[0]) * point[1] + b[0] * a[1] - b[1] * a[0])
    den = _math.hypot(b[1] - a[1], b[0] - a[0])
    if den == 0:
        raise ValueError("degenerate segment")
    return num / den


def rect_area(rect):
    "مساحة مستطيل (x، y، عرض، ارتفاع)."
    _w, _h = _check_rect(rect)
    return abs(_w * _h)


def _check_rect(rect):
    if len(rect) != 4:
        raise ValueError("rect must be (x, y, w, h)")
    return rect[2], rect[3]


def rect_contains(rect, point):
    "هل نقطة داخل مستطيل (شاملة الحواف)؟"
    x, y, w, h = rect
    px, py = point
    low_x, high_x = min(x, x + w), max(x, x + w)
    low_y, high_y = min(y, y + h), max(y, y + h)
    return low_x <= px <= high_x and low_y <= py <= high_y


def rect_intersection(a, b):
    "مستطيل التقاطع أو None."
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    left = max(ax, bx)
    right = min(ax + aw, bx + bw)
    bottom = max(ay, by)
    top = min(ay + ah, by + bh)
    if right <= left or top <= bottom:
        return None
    return (left, bottom, right - left, top - bottom)


def rect_union(a, b):
    "أصغر مستطيل يشمل اثنين."
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    left = min(ax, bx)
    bottom = min(ay, by)
    right = max(ax + aw, bx + bw)
    top = max(ay + ah, by + bh)
    return (left, bottom, right - left, top - bottom)


def circle_area(radius):
    "مساحة دائرة."
    if radius < 0:
        raise ValueError("radius must be >= 0")
    return _math.pi * radius ** 2


def circle_circumference(radius):
    "محيط دائرة."
    if radius < 0:
        raise ValueError("radius must be >= 0")
    return 2 * _math.pi * radius


def point_in_circle(center, radius, point):
    "هل نقطة داخل دائرة (شاملة الحافة)؟"
    return distance(center, point) <= radius


def circles_overlap(c1, r1, c2, r2):
    "هل دائرتان متداخلتان؟"
    return distance(c1, c2) <= r1 + r2


def bounding_box(points):
    "أصغر مستطيل يحيط بمجموعة نقاط."
    if not points:
        raise ValueError("no points")
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    left, bottom = min(xs), min(ys)
    right, top = max(xs), max(ys)
    return (left, bottom, right - left, top - bottom)


def segments_intersect(p1, p2, p3, p4):
    "هل قطعتان مستقيمتان تتقاطعان (حصري الاتجاه)؟"

    def orient(a, b, c):
        val = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if val > 1e-12:
            return 1
        if val < -1e-12:
            return -1
        return 0

    def on_segment(a, b, c):
        return (min(a[0], b[0]) <= c[0] <= max(a[0], b[0])
                and min(a[1], b[1]) <= c[1] <= max(a[1], b[1]))

    d1 = orient(p3, p4, p1)
    d2 = orient(p3, p4, p2)
    d3 = orient(p1, p2, p3)
    d4 = orient(p1, p2, p4)
    if d1 != d2 and d3 != d4:
        return True
    if d1 == 0 and on_segment(p3, p4, p1):
        return True
    if d2 == 0 and on_segment(p3, p4, p2):
        return True
    if d3 == 0 and on_segment(p1, p2, p3):
        return True
    if d4 == 0 and on_segment(p1, p2, p4):
        return True
    return False


def polygon_perimeter(points):
    "محيط مضلع مفتوح (قائمة نقاط بالترتيب)."
    if len(points) < 2:
        raise ValueError("need at least 2 points")
    total = 0.0
    n = len(points)
    for i in range(n):
        total += distance(points[i], points[(i + 1) % n])
    return total


__all__ = [
    "distance", "midpoint", "lerp_point", "slope_intercept", "line_distance",
    "rect_area", "rect_contains", "rect_intersection", "rect_union",
    "circle_area", "circle_circumference", "point_in_circle", "circles_overlap",
    "bounding_box", "segments_intersect", "polygon_perimeter",
]
