"""اختبارات luna_daily_temperatures — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_daily_temperatures import (
    coldest_so_far,
    daily_temperatures,
    longest_warm_streak,
    temperature_trend,
    warmer_days_count,
)


def test_temps():
    assert daily_temperatures([73, 74, 75, 71, 69, 72, 76, 73]) == [1, 1, 4, 2, 1, 1, 0, 0]
    assert daily_temperatures([30, 40, 50, 60]) == [1, 1, 1, 0]
    assert daily_temperatures([]) == []
    assert daily_temperatures([5]) == [0]


def test_warmer():
    assert warmer_days_count([73, 74, 75], 0) == 1
    assert warmer_days_count([75, 71, 69], 0) == 0


def test_warmer_bad():
    try:
        warmer_days_count([1], 9)
        assert False, "expected IndexError"
    except IndexError:
        pass


def test_coldest():
    assert coldest_so_far([3, 1, 2, 0]) == [3, 1, 1, 0]
    assert coldest_so_far([]) == []


def test_trend():
    assert temperature_trend([1, 2, 2, 1]) == ["up", "flat", "down"]
    assert temperature_trend([1]) == []


def test_streak():
    assert longest_warm_streak([20, 25, 26, 18, 30, 31, 32], 24) == 3
    assert longest_warm_streak([], 10) == 0
