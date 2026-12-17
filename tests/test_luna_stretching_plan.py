"""اختبارات luna_stretching_plan — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_stretching_plan import (
    CATALOG,
    intensity_label,
    session_time,
    split_sides,
    weekly_minutes,
)


def test_session_time():
    assert session_time(["hamstrings"]) == 60
    assert session_time(["hamstrings", "neck"]) == 80
    assert session_time(["hamstrings"], rounds=1) == 30
    assert session_time(["hamstrings"], rounds=2, hold_scale=0.5) == 30
    try:
        session_time([])
        assert False
    except ValueError:
        pass
    try:
        session_time(["alien_muscle"])
        assert False
    except KeyError:
        pass


def test_split_sides():
    assert split_sides("calves", 25, 2) == 100
    assert split_sides("calves", 30, 1) == 60
    try:
        split_sides("nope", 25, 2)
        assert False
    except KeyError:
        pass


def test_weekly_minutes():
    assert weekly_minutes(["hamstrings"], 5) == 5.0
    assert weekly_minutes(["back"], 3) == 4.0
    try:
        weekly_minutes(["hamstrings"], 0)
        assert False
    except ValueError:
        pass


def test_intensity_label():
    assert intensity_label(15) == "dynamic"
    assert intensity_label(30) == "static"
    assert intensity_label(45) == "static"
    assert intensity_label(60) == "long_static"
    try:
        intensity_label(0)
        assert False
    except ValueError:
        pass


def test_catalog():
    assert "back" in CATALOG
    assert CATALOG["neck"] == 20
