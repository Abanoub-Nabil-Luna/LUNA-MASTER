"""اختبارات luna_lunch_walk — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_lunch_walk import (
    best_slot,
    calories_walked,
    loop_distance,
    streak_week,
    weekly_distance,
)


def test_loop_distance():
    assert loop_distance(24) == 2.0
    assert loop_distance(12) == 1.0
    assert loop_distance(0) == 0.0
    try:
        loop_distance(10, 0)
        assert False
    except ValueError:
        pass


def test_calories_walked():
    assert calories_walked(20, 70) == 70.0
    assert calories_walked(0, 70) == 0.0
    try:
        calories_walked(20, 0)
        assert False
    except ValueError:
        pass


def test_streak_week():
    assert streak_week([20, 25, 10, 20, 0, 30, 20]) == 5
    assert streak_week([]) == 0
    assert streak_week([0, 5]) == 0


def test_best_slot():
    assert best_slot(60, 30) == 30.0
    assert best_slot(30, 45) == 0.0
    try:
        best_slot(-5, 10)
        assert False
    except ValueError:
        pass


def test_weekly_distance():
    days = [20, 20, 20, 20, 20, 0, 0]
    assert weekly_distance(days) == 8.33
    assert weekly_distance([]) == 0.0
