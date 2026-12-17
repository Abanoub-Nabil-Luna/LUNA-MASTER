"""اختبارات luna_date_range — دفعة w6."""
import datetime as dt
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_date_range import (
    days_between,
    iterate_days,
    iterate_months,
    iterate_weeks,
    is_weekend,
    month_starts,
    parse_date,
    parse_or_none,
    quarters_in,
    split_range,
)


def test_parse_date():
    assert parse_date("2026-01-15") == dt.date(2026, 1, 15)
    try:
        parse_date("not a date")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_parse_or_none():
    assert parse_or_none("2026-01-15") == dt.date(2026, 1, 15)
    assert parse_or_none("bad") is None
    assert parse_or_none("") is None


def test_days_between():
    assert days_between("2026-01-01", "2026-01-31") == 30
    assert days_between("2026-01-31", "2026-01-01") == -30
    assert days_between("2026-03-01", "2026-03-01") == 0


def test_iterate_days():
    days = iterate_days("2026-01-01", "2026-01-05")
    assert len(days) == 5
    assert days[0] == dt.date(2026, 1, 1)
    assert days[-1] == dt.date(2026, 1, 5)
    assert iterate_days("2026-01-01", "2026-01-10", step=4) == [
        dt.date(2026, 1, 1), dt.date(2026, 1, 5), dt.date(2026, 1, 9),
    ]


def test_iterate_days_invalid_step():
    try:
        iterate_days("2026-01-01", "2026-01-02", step=0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_iterate_weeks_fridays():
    fridays = iterate_weeks("2026-01-01", "2026-01-31", weekday=4)
    assert all(d.weekday() == 4 for d in fridays)
    assert len(fridays) == 5


def test_iterate_months_basic():
    months = iterate_months("2026-01-15", "2026-05-15")
    assert [m.month for m in months] == [1, 2, 3, 4, 5]
    assert all(m.day == 15 for m in months)


def test_iterate_months_end_of_month():
    months = iterate_months("2026-01-31", "2026-04-30", preserve_eom=True)
    assert months[0].day == 31
    assert months[1].day == 28
    assert months[2].day == 31
    assert months[3].day == 30


def test_month_starts():
    starts = month_starts("2026-01-10", "2026-03-25")
    assert starts == [dt.date(2026, 1, 1), dt.date(2026, 2, 1), dt.date(2026, 3, 1)]


def test_quarters_in():
    quarters = quarters_in("2026-02-01", "2026-11-30")
    assert len(quarters) == 4
    assert quarters[0] == dt.date(2026, 4, 1)
    assert quarters[-1] == dt.date(2026, 10, 1)


def test_is_weekend_default_friday_saturday():
    assert is_weekend(dt.date(2026, 1, 16)) is True
    assert is_weekend(dt.date(2026, 1, 17)) is True
    assert is_weekend(dt.date(2026, 1, 18)) is False


def test_split_range():
    pieces = split_range("2026-01-01", "2026-01-10", 3)
    assert len(pieces) == 3
    assert pieces[0][0] == dt.date(2026, 1, 1)
    assert pieces[-1][1] == dt.date(2026, 1, 10)
    covered = sum((b - a).days + 1 for a, b in pieces)
    assert covered == 10
