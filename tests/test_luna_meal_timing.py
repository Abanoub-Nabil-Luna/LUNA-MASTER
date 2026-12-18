"""اختبارات luna_meal_timing — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_meal_timing import (
    build_schedule,
    eating_window,
    gap_hours,
    next_meal,
    regularity_score,
    validate_hour,
)


def test_validate_hour():
    assert validate_hour(0) is True
    assert validate_hour(23) is True
    assert validate_hour(24) is False
    assert validate_hour(-1) is False


def test_build_schedule():
    schedule = build_schedule({"breakfast": 8, "lunch": 13})
    assert schedule == {"breakfast": 8, "lunch": 13}
    try:
        build_schedule({"breakfast": 25})
        assert False
    except ValueError:
        pass
    try:
        build_schedule({})
        assert False
    except ValueError:
        pass


def test_gap_hours():
    assert gap_hours({"a": 8, "b": 13, "c": 20}) == 7
    assert gap_hours({"a": 8, "b": 12}) == 4


def test_next_meal():
    schedule = {"breakfast": 8, "lunch": 13, "dinner": 20}
    assert next_meal(schedule, 7) == "breakfast"
    assert next_meal(schedule, 15) == "dinner"
    assert next_meal(schedule, 21) == "breakfast"
    try:
        next_meal(schedule, 24)
        assert False
    except ValueError:
        pass


def test_eating_window():
    schedule = {"breakfast": 8, "lunch": 13, "dinner": 20}
    assert eating_window(schedule) == 12


def test_regularity_score():
    schedule = {"breakfast": 8, "lunch": 13}
    assert regularity_score(schedule, {"breakfast": 8, "lunch": 13}) == 100.0
    assert regularity_score(schedule, {"breakfast": 9, "lunch": 13}) == 90.0
    try:
        regularity_score(schedule, {"midnight": 2})
        assert False
    except KeyError:
        pass
