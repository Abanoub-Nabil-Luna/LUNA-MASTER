"""اختبارات luna_workout_plan — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_workout_plan import (
    days_per_week,
    rest_days,
    session_minutes,
    weekly_minutes,
    weekly_volume,
)


def test_days_per_week():
    assert days_per_week("full_body") == 3
    assert days_per_week("push_pull_legs") == 6
    try:
        days_per_week("bro_split")
        assert False
    except KeyError:
        pass


def test_rest_days():
    assert rest_days("full_body") == 4
    assert rest_days("push_pull_legs") == 1


def test_weekly_volume():
    assert weekly_volume("full_body", 6) == 18
    assert weekly_volume("upper_lower", 6) == 24
    try:
        weekly_volume("full_body", 0)
        assert False
    except ValueError:
        pass


def test_session_minutes():
    assert session_minutes(20) == 45.0
    assert session_minutes(10, 60, 30) == 15.0
    try:
        session_minutes(0)
        assert False
    except ValueError:
        pass


def test_weekly_minutes():
    assert weekly_minutes("full_body", 6) == 135.0
    assert weekly_minutes("push_pull_legs", 6) == 270.0
