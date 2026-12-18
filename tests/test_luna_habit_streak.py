"""اختبارات luna_habit_streak — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_habit_streak import (
    completion_pct,
    current_streak,
    longest_streak,
    milestone_for,
    streak_report,
)


def test_current_streak():
    assert current_streak([True, True, False, True]) == 1
    assert current_streak([True, True, True]) == 3
    assert current_streak([]) == 0
    assert current_streak([False]) == 0


def test_longest_streak():
    assert longest_streak([True, True, False, True, True, True]) == 3
    assert longest_streak([False, False]) == 0


def test_completion_pct():
    assert completion_pct([True, False, True, True]) == 75.0
    try:
        completion_pct([])
        assert False
    except ValueError:
        pass


def test_streak_report():
    report = streak_report([True, True, True, False, True])
    assert report["current"] == 1
    assert report["longest"] == 3
    assert report["completion"] == 80.0


def test_milestone_for():
    assert milestone_for(1) == 0
    assert milestone_for(5) == 3
    assert milestone_for(30) == 30
    assert milestone_for(150) == 100
    try:
        milestone_for(-1)
        assert False
    except ValueError:
        pass
