"""اختبارات luna_lin_regression — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_lin_regression import (
    fit,
    forecast_x_for_y,
    mae,
    pearson_r,
    predict,
    predict_all,
    residuals,
    r_squared,
    rmse,
    summary,
)


def test_fit_perfect_line():
    slope, intercept = fit([1, 2, 3], [2, 4, 6])
    assert abs(slope - 2) < 1e-9
    assert abs(intercept) < 1e-9


def test_fit_negative_slope():
    slope, intercept = fit([1, 2, 3], [3, 2, 1])
    assert abs(slope + 1) < 1e-9
    assert abs(intercept - 4) < 1e-9


def test_fit_requires_two_points():
    try:
        fit([1], [1])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_fit_zero_variance_x():
    try:
        fit([5, 5, 5], [1, 2, 3])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_predict():
    assert predict(10, 2, 1) == 21
    assert predict_all([0, 1], 2, 1) == [1, 3]


def test_residuals_zero_for_perfect():
    res = residuals([1, 2, 3], [2, 4, 6], 2, 0)
    assert all(abs(r) < 1e-9 for r in res)


def test_r_squared_perfect_and_poor():
    assert abs(r_squared([1, 2, 3], [2, 4, 6], 2, 0) - 1) < 1e-9
    assert r_squared([1, 2, 3], [1, 1, 1], 2, 0) == 0.0


def test_pearson_bounds_and_sign():
    assert abs(pearson_r([1, 2, 3], [2, 4, 6]) - 1) < 1e-9
    assert abs(pearson_r([1, 2, 3], [3, 2, 1]) + 1) < 1e-9
    assert pearson_r([1, 1, 1], [1, 2, 3]) == 0.0


def test_rmse_mae():
    xs = [1, 2, 3]
    ys = [2, 3, 7]
    slope, intercept = fit(xs, ys)
    assert rmse(xs, ys, slope, intercept) >= mae(xs, ys, slope, intercept) >= 0


def test_summary_keys():
    s = summary([1, 2, 3, 4], [2, 4, 6, 8])
    for key in ["slope", "intercept", "r2", "r", "rmse", "mae"]:
        assert key in s
    assert abs(s["slope"] - 2) < 1e-9
    assert abs(s["r2"] - 1) < 1e-9


def test_forecast_x_for_y():
    assert abs(forecast_x_for_y(21, 2, 1) - 10) < 1e-9
    try:
        forecast_x_for_y(5, 0, 5)
        assert False, "expected ValueError"
    except ValueError:
        pass
