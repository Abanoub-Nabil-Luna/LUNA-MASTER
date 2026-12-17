"""اختبارات luna_exp_smoothing — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_exp_smoothing import backtest, forecast, holt, holt_winters, ses


def test_ses_constant():
    smoothed, fc = ses([5, 5, 5, 5], 0.5, forecast_steps=2)
    assert all(abs(s - 5) < 1e-9 for s in smoothed)
    assert fc == [5, 5]


def test_ses_rising_pulls_toward_last():
    smoothed, fc = ses([1, 2, 3, 4], 0.8, forecast_steps=1)
    assert smoothed[-1] > 3
    assert fc[0] == smoothed[-1]


def test_ses_length():
    smoothed, _ = ses([1, 2, 3], 0.3)
    assert len(smoothed) == 3


def test_ses_invalid_alpha():
    for bad in [0, -1, 2]:
        try:
            ses([1], bad)
            assert False, "expected ValueError"
        except ValueError:
            pass


def test_ses_empty_raises():
    try:
        ses([], 0.5)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_holt_linear_trend_forecast():
    data = [10, 20, 30, 40, 50]
    _sm, fc = holt(data, 0.9, 0.9, forecast_steps=2)
    assert fc[0] > 50
    assert fc[1] > fc[0]


def test_holt_needs_two_points():
    try:
        holt([1], 0.5, 0.5)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_holt_invalid_beta():
    try:
        holt([1, 2], 0.5, 0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_holt_winters_seasonal():
    data = [10, 12, 14, 16, 10, 12, 14, 16, 10, 12, 14, 16]
    smoothed, fc = holt_winters(data, 0.5, 0.3, 0.4, 4, forecast_steps=4)
    assert len(smoothed) == len(data)
    assert len(fc) == 4


def test_holt_winters_needs_two_periods():
    try:
        holt_winters([1, 2, 3], 0.5, 0.5, 0.5, 4)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_forecast_dispatch():
    assert forecast([1, 2, 3], steps=1, method="ses") == [3.0]
    fc = forecast([10, 20, 30], steps=1, method="holt")
    assert fc[0] > 30
    try:
        forecast([1], method="bogus")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_backtest_linear():
    data = [10, 20, 30, 40, 50, 60, 70, 80, 90, 100]
    result = backtest(data, train_ratio=0.9, alpha=0.9, beta=0.9)
    assert result["actual"] == 100
    assert result["predicted"] > 80
    assert result["abs_error"] == abs(result["error"])


def test_backtest_invalid_ratio():
    try:
        backtest([1, 2, 3], train_ratio=1.5)
        assert False, "expected ValueError"
    except ValueError:
        pass
