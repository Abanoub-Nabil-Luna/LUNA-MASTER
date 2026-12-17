"""اختبارات luna_sliding_window — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_sliding_window import (
    diffs,
    expanding_max,
    lag_features,
    moving_volatility,
    pct_changes,
    rolling_apply,
    sliding_max,
    sliding_mean,
    sliding_min,
    sliding_sums,
    windows,
)


def test_windows_basic():
    assert windows([1, 2, 3, 4], 2) == [[1, 2], [2, 3], [3, 4]]
    assert windows([1, 2, 3, 4], 2, step=2) == [[1, 2], [3, 4]]


def test_windows_pad_short():
    assert windows([1], 3, pad=True) == [[1, None, None]]


def test_windows_pad_tail():
    out = windows([1, 2, 3, 4, 5], 2, step=2, pad=True)
    assert out[-1] == [4, 5]


def test_windows_bad_args():
    for kwargs in [{"size": 0}, {"step": 0}]:
        try:
            windows([1, 2], 2, **kwargs)
            assert False, "expected ValueError"
        except ValueError:
            pass


def test_sliding_sums():
    assert sliding_sums([1, 2, 3, 4], 2) == [3, 5, 7]


def test_sliding_max_min():
    assert sliding_max([1, 5, 2], 2) == [5, 5]
    assert sliding_min([1, 5, 2], 2) == [1, 2]


def test_sliding_mean():
    assert sliding_mean([1, 2, 3, 4], 2) == [1.5, 2.5, 3.5]


def test_rolling_apply():
    assert rolling_apply([1, 2, 3], 2, lambda w: w[0] * w[1]) == [2, 6]


def test_expanding_max():
    assert expanding_max([3, 1, 4, 1, 5]) == [3, 3, 4, 4, 5]


def test_diffs():
    assert diffs([10, 7, 9]) == [-3, 2]
    assert diffs([1]) == []


def test_pct_changes():
    assert pct_changes([100, 110]) == [10.0]
    assert pct_changes([100, 50]) == [-50.0]
    assert pct_changes([0, 5]) == [None]


def test_moving_volatility_constant():
    assert moving_volatility([5, 5, 5, 5], 2) == [0.0, 0.0, 0.0]


def test_moving_volatility_spread():
    vals = moving_volatility([0, 10, 0, 10], 2)
    assert vals[0] == 5.0


def test_lag_features():
    assert lag_features([1, 2, 3], 1) == [[2, 1], [3, 2]]
    assert lag_features([1, 2, 3], 2) == [[3, 2, 1]]


def test_lag_features_bad():
    try:
        lag_features([1], 0)
        assert False, "expected ValueError"
    except ValueError:
        pass
