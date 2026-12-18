"""اختبارات luna_step_goal — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_step_goal import (
    calories_estimate,
    days_met,
    goal_for,
    progress_pct,
    remaining,
)


def test_goal_for():
    assert goal_for(30, "moderate") == 8000
    assert goal_for(30, "active") == 10000
    assert goal_for(30, "sedentary") == 6000
    assert goal_for(70, "active") == 9000
    assert goal_for(70, "sedentary") == 5000
    try:
        goal_for(30, "extreme")
        assert False
    except ValueError:
        pass


def test_progress_pct():
    assert progress_pct(5000, 10000) == 50
    assert progress_pct(12000, 10000) == 100
    assert progress_pct(0, 10000) == 0
    try:
        progress_pct(100, 0)
        assert False
    except ValueError:
        pass


def test_days_met():
    assert days_met([10000, 9000, 5000], 8000) == 2
    assert days_met([], 8000) == 0
    assert days_met([8000, 8000], 8000) == 2


def test_remaining():
    assert remaining(3000, 10000) == 7000
    assert remaining(12000, 10000) == 0
    assert remaining(0, 10000) == 10000


def test_calories_estimate():
    assert calories_estimate(10000, 70) == 315.0
    assert calories_estimate(0, 70) == 0.0
    try:
        calories_estimate(100, 0)
        assert False
    except ValueError:
        pass
