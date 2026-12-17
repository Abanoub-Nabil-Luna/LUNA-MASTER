"""اختبارات luna_week_range — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import datetime as _dt

from modules.core.luna_week_range import (
        count_weekdays,
        days_between,
        month_bounds,
        split_range,
        week_bounds,
)


def test_days_between():
        assert days_between("2024-01-01", "2024-01-07") == 7
        assert days_between("2024-01-01", "2024-01-01") == 1


def test_days_between_reversed():
        try:
                days_between("2024-01-07", "2024-01-01")
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_week_bounds():
        out = week_bounds("2024-01-10", 2)
        assert out[0] == (_dt.date(2024, 1, 8), _dt.date(2024, 1, 14))
        assert out[1] == (_dt.date(2024, 1, 15), _dt.date(2024, 1, 21))


def test_month_bounds():
        assert month_bounds(2024, 2) == (_dt.date(2024, 2, 1), _dt.date(2024, 2, 29))
        assert month_bounds(2024, 12) == (_dt.date(2024, 12, 1), _dt.date(2024, 12, 31))


def test_month_bounds_bad():
        try:
                month_bounds(2024, 13)
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_split_range():
        out = split_range("2024-01-01", "2024-01-10", 2)
        assert out[0] == (_dt.date(2024, 1, 1), _dt.date(2024, 1, 5))
        assert out[1] == (_dt.date(2024, 1, 6), _dt.date(2024, 1, 10))


def test_count_weekdays():
        assert count_weekdays("2024-01-08", "2024-01-12") == 5
        assert count_weekdays("2024-01-08", "2024-01-14") == 5
        assert count_weekdays("2024-01-08", "2024-01-14", weekdays=(5, 6)) == 2
