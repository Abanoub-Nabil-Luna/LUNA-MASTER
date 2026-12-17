"""اختبارات luna_workout_history — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_workout_history import (
    gap_days,
    most_frequent,
    streak_days,
    weekly_frequency,
)


def test_streak_days():
    dates = ["2024-01-01", "2024-01-02", "2024-01-03", "2024-01-07"]
    assert streak_days(dates) == 3
    assert streak_days([]) == 0
    assert streak_days(["2024-01-05"]) == 1
    assert streak_days(["2024-01-05", "2024-01-05"]) == 1


def test_weekly_frequency():
    dates = ["2024-01-01", "2024-01-03", "2024-01-08"]
    counts = weekly_frequency(dates)
    assert counts[(2024, 1)] == 2
    assert counts[(2024, 2)] == 1
    assert weekly_frequency([]) == {}


def test_most_frequent():
    dates = ["2024-01-01", "2024-01-08", "2024-01-03"]
    assert most_frequent(dates) == 0
    assert most_frequent([]) is None


def test_gap_days():
    dates = ["2024-01-01", "2024-01-02", "2024-01-09"]
    assert gap_days(dates) == 7
    assert gap_days(["2024-01-01"]) == 0
    assert gap_days([]) is None
