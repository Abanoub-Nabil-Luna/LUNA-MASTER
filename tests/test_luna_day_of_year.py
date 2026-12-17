"""اختبارات luna_day_of_year — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_day_of_year import (
    day_of_year,
    days_remaining,
    from_day_of_year,
    is_last_day_of_month,
    iso_week_simple,
    midyear_date,
    month_day_counts,
    progress_of_year,
    quarter_days,
)


def test_day_of_year():
    assert day_of_year(2024, 1, 1) == 1
    assert day_of_year(2024, 12, 31) == 366
    assert day_of_year(2023, 12, 31) == 365
    assert day_of_year(2024, 2, 29) == 60


def test_from_day_of_year():
    assert from_day_of_year(2024, 1) == (1, 1)
    assert from_day_of_year(2024, 60) == (2, 29)
    assert from_day_of_year(2023, 60) == (3, 1)
    assert from_day_of_year(2024, 366) == (12, 31)


def test_from_day_of_year_bad():
    try:
        from_day_of_year(2023, 366)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_roundtrip():
    for year, month, day in [(2024, 3, 15), (2023, 7, 4), (2000, 12, 25)]:
        doy = day_of_year(year, month, day)
        assert from_day_of_year(year, doy) == (month, day)


def test_days_remaining():
    assert days_remaining(2023, 12, 31) == 0
    assert days_remaining(2023, 1, 1) == 364
    assert days_remaining(2024, 12, 31) == 0


def test_iso_week_simple():
    assert iso_week_simple(2024, 1, 1) == 1
    assert iso_week_simple(2024, 1, 8) == 2
    assert iso_week_simple(2024, 12, 31) == 53


def test_quarter_days():
    out = quarter_days(2023)
    assert out == [1, 91, 182, 274]


def test_progress_of_year():
    assert progress_of_year(2023, 1, 1) == 0.0027
    assert progress_of_year(2023, 12, 31) == 1.0


def test_midyear_date():
    assert midyear_date(2023) == (7, 2)


def test_is_last_day_of_month():
    assert is_last_day_of_month(2024, 2, 29) is True
    assert is_last_day_of_month(2024, 2, 28) is False
    assert is_last_day_of_month(2023, 2, 28) is True


def test_month_day_counts():
    assert sum(month_day_counts(2024)) == 366
    assert sum(month_day_counts(2023)) == 365
    assert month_day_counts(2023)[1] == 28
