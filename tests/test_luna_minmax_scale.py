"""اختبارات luna_minmax_scale — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_minmax_scale import (
    clamp,
    inverse_minmax,
    mean_scale,
    minmax,
    robust_scale,
    scale_column,
    unit_vector,
    zscore,
)


def test_minmax_default():
    assert minmax([0, 5, 10]) == [0.0, 0.5, 1.0]


def test_minmax_custom_range():
    out = minmax([0, 10], low=-1, high=1)
    assert out == [-1.0, 1.0]


def test_minmax_constant():
    out = minmax([7, 7, 7], low=0, high=1)
    assert all(abs(v - 0.5) < 1e-9 for v in out)


def test_minmax_invalid_range():
    try:
        minmax([1, 2], low=1, high=1)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_minmax_empty():
    try:
        minmax([])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_zscore_standardized():
    out = zscore([1, 2, 3])
    assert abs(sum(out)) < 1e-9
    assert out[0] < 0 < out[2]


def test_zscore_constant_zero():
    assert zscore([4, 4, 4]) == [0.0, 0.0, 0.0]


def test_mean_scale():
    out = mean_scale([1, 3])
    assert abs(out[1] / out[0] - 3) < 1e-9


def test_robust_scale_median_centered():
    out = robust_scale([1, 2, 3, 4, 100])
    assert out[2] == 0.0
    assert out[4] > out[3]


def test_clamp():
    assert clamp([-5, 0, 5, 20], 0, 10) == [0, 0, 5, 10]


def test_clamp_invalid():
    try:
        clamp([1], 5, 0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_scale_column_minmax():
    matrix = [[0, 100], [5, 100], [10, 100]]
    scaled = scale_column(matrix, 0, "minmax")
    assert scaled[0][0] == 0.0
    assert scaled[2][0] == 1.0
    assert scaled[1][1] == 100


def test_scale_column_zscore_and_robust():
    matrix = [[1], [2], [3]]
    z = scale_column(matrix, 0, "zscore")
    assert abs(sum(r[0] for r in z)) < 1e-9
    r = scale_column(matrix, 0, "robust")
    assert r[1][0] == 0.0


def test_scale_column_unknown_method():
    try:
        scale_column([[1]], 0, "bogus")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_unit_vector():
    out = unit_vector([3, 4])
    assert abs(out[0] - 0.6) < 1e-9
    assert abs(out[1] - 0.8) < 1e-9
    assert unit_vector([0, 0]) == [0.0, 0.0]


def test_inverse_minmax_round_trip():
    original = [10, 20, 30]
    scaled = minmax(original)
    restored = inverse_minmax(scaled, 10, 30)
    assert all(abs(a - b) < 1e-9 for a, b in zip(original, restored))
