"""اختبارات luna_fiber_tracker — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_fiber_tracker import (
    fiber_gap,
    fiber_grams,
    goal_progress,
    daily_total,
    top_sources,
)


def test_fiber_grams():
    assert fiber_grams("oats", 100) == 10.0
    assert fiber_grams("apple", 200) == 4.8
    assert fiber_grams("apple", 0) == 0.0
    try:
        fiber_grams("chips", 100)
        assert False
    except KeyError:
        pass


def test_daily_total():
    total = daily_total([("oats", 100), ("apple", 100)])
    assert total == 12.4
    assert daily_total([]) == 0.0


def test_goal_progress():
    assert goal_progress(15) == 50
    assert goal_progress(45) == 100
    assert goal_progress(0) == 0
    try:
        goal_progress(10, 0)
        assert False
    except ValueError:
        pass


def test_top_sources():
    out = top_sources([("oats", 100), ("apple", 200), ("lentils", 100)])
    assert out[0] == ("oats", 10.0)
    assert out[1] == ("apple", 4.8)
    assert top_sources([]) == []


def test_fiber_gap():
    assert fiber_gap(20) == 10.0
    assert fiber_gap(35) == 0.0
    try:
        fiber_gap(-1)
        assert False
    except ValueError:
        pass
