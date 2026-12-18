"""اختبارات luna_step_counter — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_step_counter import (
    best_day,
    goal_pct,
    steps_km,
    streak_days,
    weekly_average,
)


def test_steps_km():
    assert steps_km(1000) == 0.76
    assert steps_km(0) == 0.0
    try:
        steps_km(-10)
        assert False
    except ValueError:
        pass


def test_goal_pct():
    assert goal_pct(8000) == 100.0
    assert goal_pct(4000) == 50.0
    assert goal_pct(16000) == 100.0


def test_weekly_average():
    assert weekly_average([8000] * 7) == 8000.0
    assert weekly_average([1000, 2000]) == 1500.0
    try:
        weekly_average([])
        assert False
    except ValueError:
        pass


def test_best_day():
    assert best_day([1, 5, 3]) == "sun"
    assert best_day([9, 1, 2], ["a", "b", "c"]) == "a"
    try:
        best_day([1], ["a", "b"])
        assert False
    except ValueError:
        pass


def test_streak_days():
    assert streak_days([9000, 8500, 3000, 9000]) == 2
    assert streak_days([3000]) == 0
    assert streak_days([]) == 0
