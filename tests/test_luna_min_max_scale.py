"""اختبارات luna_min_max_scale — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_min_max_scale import (
        clamp_to_range,
        min_max_scale,
        rescale,
        standardize,
        total_scale,
        unit_scale,
)


def test_min_max_scale():
        assert min_max_scale([0, 5, 10]) == [0.0, 0.5, 1.0]


def test_min_max_scale_custom():
        out = min_max_scale([0, 10], 0.0, 100.0)
        assert out == [0.0, 100.0]


def test_min_max_constant():
        assert min_max_scale([7, 7]) == [0.0, 0.0]


def test_min_max_bad_range():
        try:
                min_max_scale([1, 2], 5, 1)
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_standardize():
        out = standardize([1, 2, 3])
        assert abs(sum(out)) < 1e-9
        assert abs(out[0] + 1.22474487) < 1e-7


def test_standardize_constant():
        assert standardize([4, 4]) == [0.0, 0.0]


def test_unit_scale():
        assert unit_scale([1, 2, -4]) == [0.25, 0.5, -1.0]
        assert unit_scale([0, 0]) == [0.0, 0.0]


def test_total_scale():
        assert total_scale([1, 1, 2]) == [0.25, 0.25, 0.5]


def test_total_scale_zero():
        try:
                total_scale([0, 0])
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_rescale():
        assert rescale(5, (0, 10), (0, 100)) == 50.0


def test_clamp():
        assert clamp_to_range([-5, 3, 99], 0, 10) == [0.0, 3.0, 10.0]
