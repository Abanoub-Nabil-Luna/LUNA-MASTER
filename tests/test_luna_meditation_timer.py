"""اختبارات luna_meditation_timer — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_meditation_timer import (
    breaths_in_session,
    breathing_pattern,
    cycle_seconds,
    session_streak,
    weekly_minutes,
)


def test_breathing_pattern():
    assert breathing_pattern("box") == (4, 4, 4, 4)
    assert breathing_pattern("478") == (4, 7, 8, 0)
    try:
        breathing_pattern("wim")
        assert False
    except KeyError:
        pass


def test_cycle_seconds():
    assert cycle_seconds("box") == 16
    assert cycle_seconds("478") == 19
    assert cycle_seconds("calm") == 10


def test_breaths_in_session():
    assert breaths_in_session(4, "box") == 15
    assert breaths_in_session(0, "box") == 0
    try:
        breaths_in_session(-1, "box")
        assert False
    except ValueError:
        pass


def test_session_streak():
    log = ["2024-01-01", "2024-01-02", "2024-01-05", "2024-01-06", "2024-01-07"]
    assert session_streak(log) == 3
    assert session_streak([]) == 0
    assert session_streak(["2024-01-01"]) == 1


def test_weekly_minutes():
    log = [("2024-01-01", 10), ("2024-01-02", 15.5)]
    assert weekly_minutes(log) == 25.5
    assert weekly_minutes([]) == 0.0
