"""اختبارات luna_water_reminder — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_water_reminder import (
    bottles_needed,
    cups_per_day,
    due_count,
    hydration_score,
    interval_minutes,
)


def test_cups_per_day():
    assert cups_per_day(2000) == 8
    assert cups_per_day(2100, 250) == 9
    assert cups_per_day(2000, 500) == 4
    try:
        cups_per_day(2000, 0)
        assert False
    except ValueError:
        pass


def test_interval_minutes():
    assert interval_minutes(420, 1320, 8) == 112.5
    try:
        interval_minutes(1320, 420, 8)
        assert False
    except ValueError:
        pass
    try:
        interval_minutes(420, 1320, 0)
        assert False
    except ValueError:
        pass


def test_due_count():
    assert due_count(600, 420, 112.5) == 1
    assert due_count(420, 420, 112.5) == 0
    assert due_count(300, 420, 112.5) == 0
    try:
        due_count(600, 420, 0)
        assert False
    except ValueError:
        pass


def test_bottles_needed():
    assert bottles_needed(2000, 500) == 4
    assert bottles_needed(2100, 500) == 5
    try:
        bottles_needed(100, 0)
        assert False
    except ValueError:
        pass


def test_hydration_score():
    assert hydration_score(6, 8) == 75
    assert hydration_score(10, 8) == 100
    assert hydration_score(0, 8) == 0
    try:
        hydration_score(2, 0)
        assert False
    except ValueError:
        pass
