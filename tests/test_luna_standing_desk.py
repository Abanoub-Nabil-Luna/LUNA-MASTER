"""اختبارات luna_standing_desk — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_standing_desk import (
    calories_standing,
    cycle_minutes,
    daily_goal_minutes,
    standing_ratio,
    transition_count,
)


def test_cycle_minutes():
    assert cycle_minutes() == {"sit": 36.0, "stand": 24.0}
    try:
        cycle_minutes(60, 1.0)
        assert False
    except ValueError:
        pass


def test_standing_ratio():
    assert standing_ratio(30, 30) == 0.5
    assert standing_ratio(0, 60) == 0.0
    assert standing_ratio(60, 0) == 1.0
    assert standing_ratio(0, 0) == 0.0
    try:
        standing_ratio(-1, 10)
        assert False
    except ValueError:
        pass


def test_daily_goal_minutes():
    assert daily_goal_minutes(480) == 144
    assert daily_goal_minutes(480, 0.5) == 240
    assert daily_goal_minutes(0) == 0
    try:
        daily_goal_minutes(480, 1.5)
        assert False
    except ValueError:
        pass


def test_transition_count():
    assert transition_count(4) == 8
    assert transition_count(0) == 0
    try:
        transition_count(-1)
        assert False
    except ValueError:
        pass


def test_calories_standing():
    assert calories_standing(120, 70) == 336.0
    assert calories_standing(0, 70) == 0.0
    try:
        calories_standing(10, 0)
        assert False
    except ValueError:
        pass
