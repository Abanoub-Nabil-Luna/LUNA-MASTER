"""اختبارات luna_vector_ops — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_vector_ops import (
    add,
    angle_between,
    chebyshev,
    cross2d,
    distance,
    dot,
    elementwise_mul,
    is_parallel,
    lerp,
    manhattan,
    norm,
    normalize,
    projection,
    scale,
    sub,
)


def test_add_sub_scale():
    assert add([1, 2], [3, 4]) == [4, 6]
    assert sub([3, 4], [1, 2]) == [2, 2]
    assert scale([1, -2], 2) == [2, -4]


def test_length_mismatch_raises():
    try:
        add([1], [1, 2])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_dot():
    assert dot([1, 2, 3], [4, 5, 6]) == 32
    assert dot([1, 0], [0, 1]) == 0


def test_norm_and_normalize():
    assert abs(norm([3, 4]) - 5) < 1e-9
    unit = normalize([3, 4])
    assert abs(norm(unit) - 1.0) < 1e-9
    assert normalize([0, 0]) == [0.0, 0.0]


def test_distances():
    assert abs(distance([0, 0], [3, 4]) - 5) < 1e-9
    assert manhattan([1, 2], [4, 6]) == 7
    assert chebyshev([1, 5], [4, 1]) == 4


def test_angle_perpendicular():
    angle = angle_between([1, 0], [0, 1], degrees=True)
    assert abs(angle - 90) < 1e-9


def test_angle_parallel():
    angle = angle_between([2, 0], [5, 0], degrees=True)
    assert abs(angle) < 1e-9


def test_angle_zero_vector_raises():
    try:
        angle_between([0, 0], [1, 1])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_cross2d():
    assert cross2d([1, 0], [0, 1]) == 1
    assert cross2d([2, 2], [1, 1]) == 0


def test_projection():
    proj = projection([3, 4], [1, 0])
    assert proj == [3.0, 0.0]


def test_projection_zero_raises():
    try:
        projection([1, 1], [0, 0])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_lerp():
    assert lerp([0, 0], [10, 20], 0.5) == [5.0, 10.0]
    assert lerp([1, 1], [2, 2], 0.0) == [1.0, 1.0]
    try:
        lerp([0], [1], 1.5)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_elementwise_mul():
    assert elementwise_mul([1, 2], [3, 4]) == [3, 8]


def test_is_parallel():
    assert is_parallel([1, 2], [2, 4]) is True
    assert is_parallel([1, 0], [0, 1]) is False
