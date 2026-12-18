"""اختبارات luna_morning_routine — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_morning_routine import (
    consistency_pct,
    fastest_plan,
    routine_score,
    total_minutes,
    wake_time,
)


def test_total_minutes():
    assert total_minutes() == 50


def test_wake_time():
    assert wake_time(9, 50) == 8.17
    assert wake_time(8, 0) == 8.0
    try:
        wake_time(24, 10)
        assert False
    except ValueError:
        pass


def test_routine_score():
    assert routine_score(["hydrate", "stretch", "shower", "breakfast"]) == 100.0
    assert routine_score(["hydrate", "gaming"]) == 50.0
    assert routine_score([]) == 0.0


def test_fastest_plan():
    assert fastest_plan(["shower", "breakfast"]) == 15
    assert fastest_plan([]) == 50
    try:
        fastest_plan("x")
        assert False
    except ValueError:
        pass


def test_consistency_pct():
    assert consistency_pct([100, 75, 50]) == 66.7
    try:
        consistency_pct([])
        assert False
    except ValueError:
        pass
