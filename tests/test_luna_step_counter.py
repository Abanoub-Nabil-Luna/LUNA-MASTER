"""اختبارات luna_step_counter — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_step_counter import (
    StepCounter,
    active_minutes,
    best_day,
    calories_from_steps,
)


def test_counter():
    counter = StepCounter(goal_steps=100)
    counter.add_steps(50)
    assert counter.progress() == 50.0
    assert counter.goal_met() is False
    counter.add_steps(50)
    assert counter.goal_met() is True
    assert counter.progress() == 100.0
    assert counter.distance_meters() == 75.0


def test_counter_errors():
    try:
        StepCounter(goal_steps=0)
        assert False
    except ValueError:
        pass
    counter = StepCounter()
    try:
        counter.add_steps(-1)
        assert False
    except ValueError:
        pass


def test_calories():
    assert calories_from_steps(100) == 4.0
    assert calories_from_steps(0) == 0.0
    try:
        calories_from_steps(-5)
        assert False
    except ValueError:
        pass


def test_active_minutes():
    assert active_minutes(200, 100) == 2.0
    try:
        active_minutes(10, 0)
        assert False
    except ValueError:
        pass


def test_best_day():
    assert best_day([100, 500, 200]) == 1
    assert best_day([]) is None

