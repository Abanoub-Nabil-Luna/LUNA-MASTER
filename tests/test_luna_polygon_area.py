"""اختبارات luna_polygon_area — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_polygon_area import (
    area,
    centroid,
    ensure_counterclockwise,
    is_clockwise,
    perimeter,
    point_in_polygon,
    regular_polygon_vertices,
    scale_about_origin,
    shoelace,
    translate,
)


SQUARE_CCW = [(0, 0), (4, 0), (4, 4), (0, 4)]
SQUARE_CW = list(reversed(SQUARE_CCW))


def test_shoelace_square():
    assert abs(shoelace(SQUARE_CCW) - 16) < 1e-9
    assert abs(shoelace(SQUARE_CW) + 16) < 1e-9


def test_area_absolute():
    assert area(SQUARE_CCW) == 16
    assert area(SQUARE_CW) == 16


def test_area_triangle():
    tri = [(0, 0), (6, 0), (0, 3)]
    assert abs(area(tri) - 9) < 1e-9


def test_shoelace_needs_three():
    try:
        shoelace([(0, 0), (1, 1)])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_centroid_square():
    cx, cy = centroid(SQUARE_CCW)
    assert abs(cx - 2) < 1e-9
    assert abs(cy - 2) < 1e-9


def test_centroid_degenerate_raises():
    try:
        centroid([(0, 0), (1, 0), (2, 0)])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_orientation_helpers():
    assert is_clockwise(SQUARE_CW) is True
    assert is_clockwise(SQUARE_CCW) is False
    assert ensure_counterclockwise(SQUARE_CW) == SQUARE_CCW
    assert ensure_counterclockwise(SQUARE_CCW) == SQUARE_CCW


def test_point_in_polygon():
    assert point_in_polygon((2, 2), SQUARE_CCW) is True
    assert point_in_polygon((5, 2), SQUARE_CCW) is False
    assert point_in_polygon((-1, 2), SQUARE_CCW) is False


def test_point_in_concave():
    l_shape = [(0, 0), (4, 0), (4, 2), (1, 2), (1, 4), (0, 4)]
    assert point_in_polygon((0.5, 3), l_shape) is True
    assert point_in_polygon((3, 3), l_shape) is False


def test_perimeter():
    assert abs(perimeter(SQUARE_CCW) - 16) < 1e-9


def test_translate_scale():
    moved = translate(SQUARE_CCW, 1, 2)
    assert moved[0] == (1, 2)
    scaled = scale_about_origin(SQUARE_CCW, 2)
    assert scaled[1] == (8, 0)
    try:
        scale_about_origin(SQUARE_CCW, -1)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_regular_polygon():
    verts = regular_polygon_vertices((0, 0), 1, 4)
    assert len(verts) == 4
    assert abs(area(verts) - 2.0) < 1e-9
    try:
        regular_polygon_vertices((0, 0), 1, 2)
        assert False, "expected ValueError"
    except ValueError:
        pass
