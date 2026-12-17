"""اختبارات luna_iso_week_date — دفعة w6."""
import os
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_iso_week_date import (
    iso_week,
    week_end,
    week_range,
    week_start,
    weeks_in_year,
)


def test_iso_week():
    assert iso_week(date(2024, 1, 4)) == (2024, 1, 4)
    assert iso_week("2024-01-01") == (2024, 1, 1)


def test_week_bounds():
    start = week_start(date(2024, 1, 3))
    assert start == date(2024, 1, 1)
    assert week_end(date(2024, 1, 3)) == date(2024, 1, 7)


def test_weeks_in_year():
    assert weeks_in_year(2020) == 53
    assert weeks_in_year(2024) == 52


def test_week_range():
    start, end = week_range(2024, 1)
    assert start == date(2024, 1, 1)
    assert end == date(2024, 1, 7)
    try:
        week_range(2024, 99)
        assert False
    except ValueError:
        pass
