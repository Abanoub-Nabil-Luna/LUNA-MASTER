"""اختبارات luna_screen_breaks — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_screen_breaks import (
    breaks_needed,
    daily_break_minutes,
    eye_strain_risk,
    next_break_in,
    rule_summary,
)


def test_breaks_needed():
    assert breaks_needed(60) == 3
    assert breaks_needed(20) == 1
    assert breaks_needed(19) == 0
    assert breaks_needed(0) == 0
    try:
        breaks_needed(60, 0)
        assert False
    except ValueError:
        pass


def test_next_break_in():
    assert next_break_in(0) == 20
    assert next_break_in(5) == 15
    assert next_break_in(20) == 20
    assert next_break_in(25) == 15
    try:
        next_break_in(-1)
        assert False
    except ValueError:
        pass


def test_rule_summary():
    assert rule_summary() == {"every_minutes": 20, "look_away_feet": 20, "look_away_seconds": 20}


def test_eye_strain_risk():
    assert eye_strain_risk(2, 6) == "low"
    assert eye_strain_risk(2, 3) == "moderate"
    assert eye_strain_risk(2, 0) == "high"
    try:
        eye_strain_risk(-1, 0)
        assert False
    except ValueError:
        pass


def test_daily_break_minutes():
    assert daily_break_minutes(8) == 4
    assert daily_break_minutes(0) == 0
    try:
        daily_break_minutes(-1)
        assert False
    except ValueError:
        pass
