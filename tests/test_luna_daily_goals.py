"""اختبارات luna_daily_goals — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_daily_goals import (
    GoalList,
    focus_top,
    priority_order,
    score_day,
)


def test_goal_list():
    goals = GoalList({"sport": 2, "read": 1})
    assert goals.progress() == 0.0
    goals.complete("sport")
    assert goals.progress() == 66.67
    assert goals.all_done() is False
    goals.complete("read")
    assert goals.all_done() is True
    assert goals.progress() == 100.0


def test_goal_errors():
    try:
        GoalList({})
        assert False
    except ValueError:
        pass
    try:
        GoalList({"x": 0})
        assert False
    except ValueError:
        pass
    goals = GoalList({"a": 1})
    try:
        goals.complete("z")
        assert False
    except KeyError:
        pass


def test_score_day():
    score = score_day({"a": 100, "b": 50}, {"a": 2, "b": 1})
    assert score == 83.33
    try:
        score_day({"a": 101}, {"a": 1})
        assert False
    except ValueError:
        pass
    try:
        score_day({"a": 50}, {"b": 1})
        assert False
    except ValueError:
        pass


def test_priority():
    order = priority_order({"a": 1, "b": 3, "c": 3})
    assert order == ["b", "c", "a"]


def test_focus_top():
    assert focus_top({"a": 1, "b": 3, "c": 2}, 2) == ["b", "c"]
    assert focus_top({"a": 1}, 0) == []

