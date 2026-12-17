"""اختبارات luna_zscore — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_zscore import (
    is_outlier_modified,
    is_outlier_z,
    modified_z,
    normalize_pair,
    pct_from_mean,
    rolling_z,
    z_of,
    z_scores,
)


def test_z_of():
    assert abs(z_of(15, 10, 5) - 1.0) < 1e-9
    assert abs(z_of(5, 10, 5) + 1.0) < 1e-9


def test_z_of_zero_sigma_raises():
    try:
        z_of(1, 1, 0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_z_scores_standardized():
    zs = z_scores([2, 4, 6, 8])
    assert abs(sum(zs)) < 1e-9
    assert abs(zs[0] - zs[3]) < 1e-9
    assert zs[0] < 0 < zs[3]


def test_z_scores_constant_zero():
    assert z_scores([3, 3, 3]) == [0.0, 0.0, 0.0]


def test_z_scores_short_raises():
    try:
        z_scores([1])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_rolling_z_flags_spike():
    data = [10, 10, 10, 10, 10, 50, 10, 10]
    zs = rolling_z(data, 4)
    assert zs[5] > 2.0


def test_rolling_z_warmup_zero():
    zs = rolling_z([1, 2, 3], 5)
    assert zs[0] == 0.0
    assert zs[1] == 0.0


def test_rolling_z_invalid_window():
    try:
        rolling_z([1, 2], 1)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_modified_z_outlier_robust():
    data = [1, 2, 3, 4, 5, 1000]
    mz = modified_z(data)
    assert abs(mz[-1]) > 3.5
    assert abs(mz[0]) < 1


def test_modified_z_constant():
    assert modified_z([7, 7, 7, 7]) == [0.0, 0.0, 0.0, 0.0]


def test_is_outlier_z():
    values = [10, 11, 12, 13, 14]
    assert is_outlier_z(50, values) is True
    assert is_outlier_z(12, values) is False
    assert is_outlier_z(12, [5, 5, 5]) is False


def test_is_outlier_modified():
    values = [1, 2, 3, 4, 5]
    assert is_outlier_modified(100, values) is True
    assert is_outlier_modified(4, values) is False


def test_pct_from_mean():
    assert abs(pct_from_mean(12, [10, 10, 10, 14]) - 1.0) < 1e-9


def test_normalize_pair():
    za, zb = normalize_pair(10, 20)
    assert abs(za + 1.0) < 1e-9
    assert abs(zb - 1.0) < 1e-9
    assert normalize_pair(5, 5) == (0.0, 0.0)
