"""اختبارات luna_vector2d — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_vector2d import (
        Vec2,
        midpoint,
        polygon_perimeter,
        zero_vector,
)


def test_add_sub():
        assert Vec2(1, 2) + Vec2(3, 4) == Vec2(4, 6)
        assert Vec2(5, 5) - Vec2(2, 3) == Vec2(3, 2)


def test_mul_and_eq():
        assert Vec2(1, 2) * 2 == Vec2(2, 4)
        assert Vec2(1, 1) == Vec2(1.0, 1.0)


def test_length():
        assert Vec2(3, 4).length() == 5.0
        assert zero_vector().length() == 0.0


def test_normalized():
        unit = Vec2(3, 4).normalized()
        assert unit.length() == 1.0


def test_normalized_zero():
        try:
                zero_vector().normalized()
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_dot_cross():
        assert Vec2(1, 0).dot(Vec2(0, 1)) == 0.0
        assert Vec2(2, 3).dot(Vec2(4, 5)) == 23.0
        assert Vec2(1, 0).cross(Vec2(0, 1)) == 1.0


def test_angle():
        assert abs(Vec2(1, 0).angle_to(Vec2(0, 1)) - 90.0) < 1e-9
        assert abs(Vec2(1, 0).angle_to(Vec2(1, 0))) < 1e-9


def test_rotated():
        out = Vec2(1, 0).rotated(90)
        assert abs(out.x) < 1e-9
        assert abs(out.y - 1.0) < 1e-9


def test_distance():
        assert Vec2(0, 0).distance_to(Vec2(3, 4)) == 5.0


def test_midpoint():
        assert midpoint(Vec2(0, 0), Vec2(4, 2)) == Vec2(2, 1)


def test_polygon_perimeter():
        square = [Vec2(0, 0), Vec2(1, 0), Vec2(1, 1), Vec2(0, 1)]
        assert polygon_perimeter(square) == 4.0
