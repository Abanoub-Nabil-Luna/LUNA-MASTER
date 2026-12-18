"""اختبارات luna_learning_log — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_learning_log import (
    balance_score,
    goal_met,
    log_session,
    top_topics,
    total_minutes,
)


def test_log_session():
    log = {}
    assert log_session(log, "python", 20) == 20
    assert log_session(log, "python", 15) == 35
    assert log_session(log, "math", 10) == 10
    try:
        log_session(log, "", 10)
        assert False
    except ValueError:
        pass
    try:
        log_session(log, "python", 0)
        assert False
    except ValueError:
        pass


def test_total_minutes():
    log = {"python": 30, "math": 20}
    assert total_minutes(log) == 50
    assert total_minutes({}) == 0


def test_goal_met():
    assert goal_met(30) is True
    assert goal_met(29) is False
    try:
        goal_met(-1)
        assert False
    except ValueError:
        pass


def test_top_topics():
    log = {"python": 60, "math": 30, "art": 10}
    assert top_topics(log) == ["python", "math", "art"]
    assert top_topics(log, 1) == ["python"]
    try:
        top_topics(log, 0)
        assert False
    except ValueError:
        pass


def test_balance_score():
    assert balance_score({"a": 10, "b": 10}) == 100.0
    assert balance_score({}) == 0.0
    low = balance_score({"a": 90, "b": 10})
    assert low < 100.0
