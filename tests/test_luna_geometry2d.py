"""اختبارات luna_geometry2d — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_geometry2d import (
    bounding_box,
    circle_area,
    circle_circumference,
    circles_overlap,
    distance,
    line_distance,
    lerp_point,
    midpoint,
    point_in_circle,
    polygon_perimeter,
    rect_area,
    rect_contains,
    rect_intersection,
    rect_union,
    segments_intersect,
)


def test_distance():
    assert abs(distance((0, 0), (3, 4)) - 5) < 1e-9
    assert distance((2, 2), (2, 2)) == 0


def test_midpoint_and_lerp():
    assert midpoint((0, 0), (10, 20)) == (5.0, 10.0)
    assert lerp_point((0, 0), (10, 20), 0.25) == (2.5, 5.0)
    try:
        lerp_point((0, 0), (1, 1), 1.5)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_line_distance():
    assert abs(line_distance((0, 5), (0, 0), (10, 0)) - 5) < 1e-9
    try:
        line_distance((0, 0), (1, 1), (1, 1))
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_rect_area_contains():
    rect = (0, 0, 10, 10)
    assert rect_area(rect) == 100
    assert rect_contains(rect, (5, 5)) is True
    assert rect_contains(rect, (11, 5)) is False
    assert rect_contains(rect, (0, 0)) is True


def test_rect_intersection():
    assert rect_intersection((0, 0, 10, 10), (5, 5, 10, 10)) == (5, 5, 5, 5)
    assert rect_intersection((0, 0, 2, 2), (5, 5, 1, 1)) is None


def test_rect_union():
    assert rect_union((0, 0, 2, 2), (1, 1, 2, 2)) == (0, 0, 3, 3)


def test_circle_metrics():
    assert abs(circle_area(1) - 3.141592653589793) < 1e-9
    assert abs(circle_circumference(1) - 6.283185307179586) < 1e-9


def test_point_in_circle():
    assert point_in_circle((0, 0), 5, (3, 4)) is True
    assert point_in_circle((0, 0), 4.9, (3, 4)) is False


def test_circles_overlap():
    assert circles_overlap((0, 0), 2, (3, 0), 2) is True
    assert circles_overlap((0, 0), 1, (5, 0), 1) is False


def test_bounding_box():
    box = bounding_box([(0, 1), (4, -2), (2, 7)])
    assert box == (0, -2, 4, 9)


def test_bounding_box_empty():
    try:
        bounding_box([])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_segments_intersect_cross_and_miss():
    assert segments_intersect((0, 0), (4, 4), (0, 4), (4, 0)) is True
    assert segments_intersect((0, 0), (1, 1), (2, 2), (3, 3)) is False


def test_segments_touch_endpoint():
    assert segments_intersect((0, 0), (2, 2), (2, 2), (4, 0)) is True


def test_polygon_perimeter_square():
    square = [(0, 0), (2, 0), (2, 2), (0, 2)]
    assert abs(polygon_perimeter(square) - 8) < 1e-9
