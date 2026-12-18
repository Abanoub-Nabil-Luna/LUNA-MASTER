"""اختبارات luna_fiber_tracker — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_fiber_tracker import (
    best_sources,
    daily_total,
    fiber_grams,
    gap_to_goal,
    goal_check,
)


def test_fiber_grams():
    assert fiber_grams("oats", 100) == 10.0
    assert fiber_grams("apple", 200) == 4.8
    assert fiber_grams("apple", 0) == 0.0
    try:
        fiber_grams("candy", 100)
        assert False
    except KeyError:
        pass


def test_daily_total():
    foods = {"oats": 100, "apple": 100}
    assert daily_total(foods) == 12.4
    assert daily_total({}) == 0.0


def test_goal_check():
    assert goal_check(30) == "met"
    assert goal_check(20) == "close"
    assert goal_check(10) == "low"
    try:
        goal_check(-1)
        assert False
    except ValueError:
        pass


def test_best_sources():
    assert best_sources()[0] == "oats"
    assert len(best_sources()) == 5


def test_gap_to_goal():
    assert gap_to_goal(12.4) == 17.6
    assert gap_to_goal(35) == 0.0
    try:
        gap_to_goal(10, -1)
        assert False
    except ValueError:
        pass
