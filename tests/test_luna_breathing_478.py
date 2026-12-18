"""اختبارات luna_breathing_478 — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_breathing_478 import (
    calm_score,
    cycle_seconds,
    daily_recommended_cycles,
    schedule_weekly_minutes,
    session_seconds,
)


def test_cycle_seconds():
    assert cycle_seconds() == 19


def test_session_seconds():
    assert session_seconds(4) == 76
    assert session_seconds(1) == 19
    try:
        session_seconds(0)
        assert False
    except ValueError:
        pass


def test_daily_recommended_cycles():
    assert daily_recommended_cycles() == 4


def test_calm_score():
    assert calm_score(4) == 100.0
    assert calm_score(2) == 50.0
    assert calm_score(8) == 100.0
    assert calm_score(0) == 0.0


def test_schedule_weekly_minutes():
    assert schedule_weekly_minutes(7) == round(76 / 60 * 7, 1)
    try:
        schedule_weekly_minutes(0)
        assert False
    except ValueError:
        pass
