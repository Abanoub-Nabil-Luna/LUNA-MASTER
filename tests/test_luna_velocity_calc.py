"""اختبارات luna_velocity_calc — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_velocity_calc import (
    completion_rate,
    forecast_sprints,
    rolling_average,
    trend_direction,
)


def test_rolling():
    assert rolling_average([1, 2, 3, 4], 2) == [1.5, 2.5, 3.5]
    assert rolling_average([5], 1) == [5.0]
    assert rolling_average([1, 2], 5) == []
    try:
        rolling_average([1], 0)
        assert False
    except ValueError:
        pass


def test_forecast():
    assert forecast_sprints(100, 40) == 3
    assert forecast_sprints(80, 40) == 2
    assert forecast_sprints(0, 40) == 0
    try:
        forecast_sprints(10, 0)
        assert False
    except ValueError:
        pass


def test_rate():
    assert completion_rate(50, 200) == 25.0
    assert completion_rate(200, 200) == 100.0
    try:
        completion_rate(5, 0)
        assert False
    except ValueError:
        pass
    try:
        completion_rate(9, 5)
        assert False
    except ValueError:
        pass


def test_trend():
    assert trend_direction([1, 2, 3]) == "up"
    assert trend_direction([3, 2, 1]) == "down"
    assert trend_direction([1, 3, 2]) == "flat"
    assert trend_direction([7]) == "flat"
