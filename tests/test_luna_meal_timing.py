"""اختبارات luna_meal_timing — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_meal_timing import (
    gap_ok,
    late_night_flag,
    meal_for_hour,
    meal_spacing,
    meals_per_day,
)


def test_meal_for_hour():
    assert meal_for_hour(7) == "breakfast"
    assert meal_for_hour(13) == "lunch"
    assert meal_for_hour(19) == "dinner"
    assert meal_for_hour(4) == "snack"
    assert meal_for_hour(23) == "snack"
    try:
        meal_for_hour(24)
        assert False
    except ValueError:
        pass


def test_gap_ok():
    assert gap_ok(12 * 60, 15 * 60) is True
    assert gap_ok(12 * 60, 14 * 60) is False
    assert gap_ok(12 * 60, 13 * 60, 30) is True
    try:
        gap_ok(15 * 60, 12 * 60)
        assert False
    except ValueError:
        pass


def test_meal_spacing():
    assert meal_spacing([8 * 60, 14 * 60, 20 * 60]) == 360.0
    assert meal_spacing([0, 60]) == 60.0
    try:
        meal_spacing([100])
        assert False
    except ValueError:
        pass


def test_late_night_flag():
    assert late_night_flag(23 * 60) is True
    assert late_night_flag(21 * 60 + 30) is False
    assert late_night_flag(23 * 60 + 59) is True


def test_meals_per_day():
    assert meals_per_day(2000) == 4
    assert meals_per_day(1000) == 3
    assert meals_per_day(1500, 300) == 5
    try:
        meals_per_day(0)
        assert False
    except ValueError:
        pass
