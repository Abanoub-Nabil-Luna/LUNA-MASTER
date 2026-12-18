"""اختبارات luna_evening_routine — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_evening_routine import (
    next_step,
    rush_flag,
    routine_score,
    streak_log,
    total_minutes,
)


def test_routine_score():
    all_steps = ["tidy_up", "prepare_clothes", "skincare", "read", "plan_tomorrow"]
    assert routine_score(all_steps) == 100
    assert routine_score([]) == 0
    assert routine_score(["tidy_up", "read"]) == 40
    try:
        routine_score("read")
        assert False
    except TypeError:
        pass


def test_total_minutes():
    all_steps = ["tidy_up", "prepare_clothes", "skincare", "read", "plan_tomorrow"]
    assert total_minutes(all_steps) == 40
    assert total_minutes([], 10) == 0
    assert total_minutes(["read"], 15) == 15
    try:
        total_minutes(all_steps, 0)
        assert False
    except ValueError:
        pass


def test_next_step():
    assert next_step([]) == "tidy_up"
    assert next_step(["tidy_up"]) == "prepare_clothes"
    all_steps = ["tidy_up", "prepare_clothes", "skincare", "read", "plan_tomorrow"]
    assert next_step(all_steps) is None


def test_rush_flag():
    assert rush_flag(10, []) is True
    assert rush_flag(60, []) is False
    all_steps = ["tidy_up", "prepare_clothes", "skincare", "read", "plan_tomorrow"]
    assert rush_flag(60, all_steps) is False
    try:
        rush_flag(10, [], 0)
        assert False
    except ValueError:
        pass


def test_streak_log():
    dates = ["2024-01-01", "2024-01-02", "2024-01-03", "2024-01-06"]
    assert streak_log(dates) == 3
    assert streak_log([]) == 0
