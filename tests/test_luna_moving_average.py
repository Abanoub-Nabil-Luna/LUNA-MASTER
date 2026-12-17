"""اختبارات luna_moving_average — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_moving_average import (
    detect_trend,
    differences,
    ema,
    ema_span,
    forecast_next_sma,
    rolling_max,
    rolling_min,
    sma,
    wma,
)


def test_sma_basic():
    assert sma([1, 2, 3, 4], 2) == [1.5, 2.5, 3.5]
    assert sma([1, 2, 3], 3) == [2.0]
    assert sma([1, 2], 3) == []


def test_sma_window_invalid():
    try:
        sma([1], 0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_sma_length():
    data = list(range(10))
    assert len(sma(data, 4)) == 7


def test_wma_weights():
    assert wma([1, 2, 3], 3) == [(1 * 1 + 2 * 2 + 3 * 3) / 6]
    assert wma([3, 1], 2) == [(3 * 1 + 1 * 2) / 3]


def test_ema_converges():
    out = ema([0, 0, 0, 10, 10, 10, 10], 0.5)
    assert out[0] == 0
    assert out[-1] > 8


def test_ema_invalid_alpha():
    for bad in [0, -0.5, 1.5]:
        try:
            ema([1, 2], bad)
            assert False, "expected ValueError for " + str(bad)
        except ValueError:
            pass


def test_ema_span_matches_alpha():
    values = [1, 2, 3, 4, 5, 6]
    assert ema_span(values, 2) == ema(values, 2.0 / 3.0)


def test_rolling_extremes():
    data = [3, 1, 4, 1, 5]
    assert rolling_max(data, 2) == [3, 4, 4, 5]
    assert rolling_min(data, 2) == [1, 1, 1, 1]
    assert rolling_max(data, 9) == []


def test_differences():
    assert differences([1, 4, 9, 16]) == [3, 5, 7]
    assert differences([1, 4, 9, 16], lag=2) == [8, 12]
    assert differences([1]) == []


def test_differences_invalid_lag():
    try:
        differences([1, 2], 0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_forecast_next_sma():
    assert forecast_next_sma([1, 2, 3, 4], 2) == 3.5
    try:
        forecast_next_sma([1], 5)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_detect_trend():
    assert detect_trend([1, 2, 3, 4]) == "up"
    assert detect_trend([4, 3, 2, 1]) == "down"
    assert detect_trend([2, 2, 2, 2]) == "flat"
    assert detect_trend([1, 3, 2]) == "flat"
