"""اختبارات luna_business_days — دفعة w6."""
import datetime as dt
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_business_days import (
    DEFAULT_WEEKEND,
    add_business_days,
    business_days_list,
    count_business_days,
    due_date,
    is_business_day,
    next_business_day,
    previous_business_day,
    weekends_between,
)


def test_default_weekend_is_friday_saturday():
    assert DEFAULT_WEEKEND == {4, 5}


def test_is_business_day():
    assert is_business_day(dt.date(2026, 1, 18)) is True
    assert is_business_day(dt.date(2026, 1, 16)) is False
    assert is_business_day(dt.date(2026, 1, 17)) is False


def test_holidays_override():
    holidays = [dt.date(2026, 1, 18)]
    assert is_business_day(dt.date(2026, 1, 18), holidays=holidays) is False


def test_next_business_day_skips_weekend():
    assert next_business_day(dt.date(2026, 1, 15)) == dt.date(2026, 1, 18)
    assert next_business_day(dt.date(2026, 1, 14)) == dt.date(2026, 1, 15)


def test_previous_business_day():
    assert previous_business_day(dt.date(2026, 1, 18)) == dt.date(2026, 1, 15)
    assert previous_business_day(dt.date(2026, 1, 19)) == dt.date(2026, 1, 18)


def test_next_skips_holiday():
    holidays = [dt.date(2026, 1, 18)]
    assert next_business_day(dt.date(2026, 1, 15), holidays=holidays) == dt.date(2026, 1, 19)


def test_add_business_days_forward():
    assert add_business_days(dt.date(2026, 1, 14), 3) == dt.date(2026, 1, 19)
    assert add_business_days(dt.date(2026, 1, 18), 1) == dt.date(2026, 1, 19)


def test_add_business_days_backward():
    assert add_business_days(dt.date(2026, 1, 19), -3) == dt.date(2026, 1, 14)
    assert add_business_days(dt.date(2026, 1, 18), 0) == dt.date(2026, 1, 18)


def test_add_with_holiday():
    holidays = [dt.date(2026, 1, 19)]
    assert add_business_days(dt.date(2026, 1, 15), 1, holidays=holidays) == dt.date(2026, 1, 20)


def test_count_business_days_week():
    count = count_business_days("2026-01-11", "2026-01-17")
    assert count == 5


def test_count_business_days_with_holiday():
    count = count_business_days("2026-01-11", "2026-01-17", holidays=[dt.date(2026, 1, 14)])
    assert count == 4


def test_count_reversed_range_symmetric():
    a = count_business_days("2026-01-11", "2026-01-17")
    b = count_business_days("2026-01-17", "2026-01-11")
    assert a == b


def test_business_days_list():
    days = business_days_list("2026-01-15", "2026-01-20")
    assert dt.date(2026, 1, 18) in days
    assert dt.date(2026, 1, 16) not in days
    assert dt.date(2026, 1, 17) not in days


def test_due_date():
    assert due_date("2026-01-14", 5) == dt.date(2026, 1, 22)


def test_weekends_between():
    ends = weekends_between("2026-01-16", "2026-01-17")
    assert ends == [dt.date(2026, 1, 16), dt.date(2026, 1, 17)]
    assert weekends_between("2026-01-18", "2026-01-18") == []
