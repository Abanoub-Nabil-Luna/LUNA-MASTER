"""اختبارات luna_date_range — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_date_range import (
    business_days,
    calendar_month,
    date_range,
    days_in_year,
    first_last_of_month,
    month_range,
    weekends_in_month,
    weekly_slots,
    year_dates,
)


def test_date_range_days():
    out = date_range((2024, 1, 1), (2024, 1, 5))
    assert out == [(2024, 1, 1), (2024, 1, 2), (2024, 1, 3), (2024, 1, 4), (2024, 1, 5)]


def test_date_range_step():
    out = date_range((2024, 1, 1), (2024, 1, 10), step_days=4)
    assert out == [(2024, 1, 1), (2024, 1, 5), (2024, 1, 9)]


def test_date_range_crosses_month():
    out = date_range((2024, 1, 30), (2024, 2, 2))
    assert out == [(2024, 1, 30), (2024, 1, 31), (2024, 2, 1), (2024, 2, 2)]


def test_date_range_bad_step():
    try:
        date_range((2024, 1, 1), (2024, 1, 5), step_days=0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_month_range():
    assert month_range(2023, 11, 4) == [(2023, 11), (2023, 12), (2024, 1), (2024, 2)]
    assert month_range(2024, 1, 0) == []


def test_month_range_bad():
    try:
        month_range(2024, 13, 1)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_calendar_month_shape():
    weeks = calendar_month(2024, 2)
    flat = [day for week in weeks for day in week]
    assert [d for d in flat if d] == list(range(1, 30))
    assert len(weeks[0]) == 7


def test_calendar_month_bad_month():
    try:
        calendar_month(2024, 13)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_weekly_slots():
    out = weekly_slots((2024, 1, 1), 3)
    assert out == [(2024, 1, 1), (2024, 1, 8), (2024, 1, 15)]


def test_days_in_year():
    assert days_in_year(2024) == 366
    assert days_in_year(2023) == 365


def test_year_dates_length():
    assert len(year_dates(2023)) == 365
    assert year_dates(2023)[0] == (2023, 1, 1)
    assert year_dates(2023)[-1] == (2023, 12, 31)


def test_first_last_of_month():
    assert first_last_of_month(2024, 2) == ((2024, 2, 1), (2024, 2, 29))
    assert first_last_of_month(2023, 4) == ((2023, 4, 1), (2023, 4, 30))


def test_weekends_in_month():
    out = weekends_in_month(2024, 1)
    assert all(day[1] == 1 for day in out)
    assert len(out) >= 8


def test_business_days():
    out = business_days((2024, 1, 1), (2024, 1, 7))
    assert (2024, 1, 6) not in out
    assert (2024, 1, 7) not in out
    assert len(out) == 5
