"""اختبارات luna_week_dates — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import datetime as _dt

from modules.core.luna_week_dates import (
        date_from_week,
        iso_week_number,
        iso_year,
        next_week,
        previous_week,
        week_dates,
        week_range_text,
        week_start,
        weeks_in_year,
)


def test_iso_week_number():
        assert iso_week_number("2024-01-04") == 1
        assert iso_week_number(_dt.date(2024, 12, 30)) == 1


def test_iso_year_boundary():
        assert iso_year("2024-12-30") == 2025


def test_week_start():
        start = week_start("2024-01-10")
        assert start == _dt.date(2024, 1, 8)
        assert start.weekday() == 0


def test_week_dates():
        days = week_dates("2024-01-10")
        assert len(days) == 7
        assert days[0] == _dt.date(2024, 1, 8)
        assert days[-1] == _dt.date(2024, 1, 14)


def test_week_range_text():
        assert week_range_text("2024-01-10") == "2024-01-08 - 2024-01-14"


def test_weeks_in_year():
        assert weeks_in_year(2024) == 52
        assert weeks_in_year(2020) == 53


def test_date_from_week():
        assert date_from_week(2024, 1, 1) == _dt.date(2024, 1, 1)
        assert date_from_week(2024, 2, 7) == _dt.date(2024, 1, 14)


def test_date_from_week_bad():
        try:
                date_from_week(2024, 54, 1)
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_next_previous():
        assert next_week("2024-01-08") == _dt.date(2024, 1, 15)
        assert previous_week("2024-01-15") == _dt.date(2024, 1, 8)
