"""اختبارات luna_habit_streak — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_habit_streak import (
    completion_rate,
    current_streak,
    longest_streak,
    milestone_next,
    streak_at_risk,
)


def test_current():
    assert current_streak([True, True, False, True]) == 1
    assert current_streak([True, True]) == 2
    assert current_streak([False]) == 0
    assert current_streak([]) == 0


def test_longest():
    assert longest_streak([True, True, False, True, True, True]) == 3
    assert longest_streak([False, False]) == 0


def test_rate():
    assert completion_rate([True, False]) == 50.0
    assert completion_rate([]) == 0.0


def test_at_risk():
    assert streak_at_risk([True], grace_days=1) is True
    assert streak_at_risk([False, True], grace_days=1) is True
    assert streak_at_risk([True, True, True], grace_days=1) is False
    assert streak_at_risk([], grace_days=1) is False


def test_milestone():
    assert milestone_next([True] * 5) == 7
    assert milestone_next([True] * 25) == 30
    assert milestone_next([True] * 100) is None
