"""اختبارات luna_morning_routine — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_morning_routine import (
    rushed_flag,
    routine_score,
    sunlight_minutes,
    time_needed,
    wake_time_calc,
)


def test_routine_score():
    all_steps = ["hydrate", "stretch", "shower", "breakfast", "plan_day"]
    assert routine_score(all_steps) == 100
    assert routine_score([]) == 0
    assert routine_score(["hydrate"]) == 20
    try:
        routine_score("hydrate")
        assert False
    except TypeError:
        pass


def test_time_needed():
    all_steps = ["hydrate", "stretch", "shower", "breakfast", "plan_day"]
    assert time_needed([]) == 50
    assert time_needed(["hydrate"]) == 40
    assert time_needed(all_steps) == 0
    try:
        time_needed([], 0)
        assert False
    except ValueError:
        pass


def test_wake_time_calc():
    assert wake_time_calc(480, 45, 15) == 420
    assert wake_time_calc(480, 60) == 405
    try:
        wake_time_calc(-5, 10)
        assert False
    except ValueError:
        pass


def test_rushed_flag():
    assert rushed_flag(420, 480, 90) is True
    assert rushed_flag(420, 480, 50) is False
    try:
        rushed_flag(-1, 480, 10)
        assert False
    except ValueError:
        pass


def test_sunlight_minutes():
    assert sunlight_minutes(30, "summer") == 15
    assert sunlight_minutes(30, "winter") == 25
    assert sunlight_minutes(70, "summer") == 20
    try:
        sunlight_minutes(30, "autumn")
        assert False
    except ValueError:
        pass
