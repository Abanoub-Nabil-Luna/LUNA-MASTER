"""اختبارات luna_stretch_desk — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_stretch_desk import (
    breaks_needed,
    daily_plan,
    routine_minutes,
    total_seconds,
    weakest_area,
)


def test_total_seconds():
    assert total_seconds() == 120


def test_routine_minutes():
    assert routine_minutes(1) == 2.0
    assert routine_minutes(3) == 6.0
    try:
        routine_minutes(0)
        assert False
    except ValueError:
        pass


def test_breaks_needed():
    assert breaks_needed(240) == 4
    assert breaks_needed(90) == 1
    assert breaks_needed(30) == 0
    try:
        breaks_needed(60, 0)
        assert False
    except ValueError:
        pass


def test_daily_plan():
    plan = daily_plan(480, 2)
    assert plan == {"breaks": 8, "stretch_minutes": 4.0}


def test_weakest_area():
    assert weakest_area({"neck": 1, "back": 0}) == "back"
    assert weakest_area({"neck": 0}) == "neck"
    try:
        weakest_area({})
        assert False
    except ValueError:
        pass
