"""اختبارات luna_cheat_meal_math — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_cheat_meal_math import (
    burn_off_minutes,
    compensation_plan,
    extra_calories,
    month_projection,
    weekly_impact,
)


def test_extra_calories():
    assert extra_calories(1200, 600) == 600.0
    assert extra_calories(500, 600) == 0.0
    try:
        extra_calories(-1, 600)
        assert False
    except ValueError:
        pass


def test_weekly_impact():
    result = weekly_impact(700, 14000)
    assert result == {"pct": 5.0, "impact": "negligible"}
    result = weekly_impact(2100, 14000)
    assert result["impact"] == "noticeable"
    result = weekly_impact(3500, 14000)
    assert result["impact"] == "significant"
    try:
        weekly_impact(100, 0)
        assert False
    except ValueError:
        pass


def test_burn_off_minutes():
    assert burn_off_minutes(600) == 51.4
    assert burn_off_minutes(0) == 0.0
    try:
        burn_off_minutes(100, 0)
        assert False
    except ValueError:
        pass


def test_compensation_plan():
    assert compensation_plan(150) == "walk_30min"
    assert compensation_plan(400) == "workout_45min"
    assert compensation_plan(900) == "active_day"
    try:
        compensation_plan(-1)
        assert False
    except ValueError:
        pass


def test_month_projection():
    assert month_projection(4, 600) == 2400.0
    assert month_projection(0, 600) == 0.0
