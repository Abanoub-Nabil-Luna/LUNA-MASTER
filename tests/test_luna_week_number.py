"""اختبارات luna_week_number — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_week_number import (
    dates_of_week,
    is_long_year,
    iso_week,
    parse_date,
    quarter_of,
    simple_week_number,
    week_range,
    weeks_between,
    weeks_in_iso_year,
    week_start,
)


def test_iso_week_known():
    got = iso_week("2024-01-04")
    assert got["week"] == 1
    assert got["iso_year"] == 2024
    assert got["weekday"] == 4


def test_iso_week_boundary():
    assert iso_week("2023-01-01")["iso_year"] == 2022
    assert iso_week("2023-01-01")["week"] == 52


def test_iso_week_end_of_year():
    assert iso_week("2024-12-30")["week"] == 1
    assert iso_week("2024-12-30")["iso_year"] == 2025


def test_parse_date():
    assert parse_date("2024-02-29").year == 2024


def test_parse_date_invalid():
    for bad in ["2023-02-29", "not-a-date", ""]:
        try:
            parse_date(bad)
            assert False, "expected ValueError"
        except ValueError:
            pass


def test_weeks_in_iso_year():
    assert weeks_in_iso_year(2020) == 53
    assert weeks_in_iso_year(2021) == 52
    assert weeks_in_iso_year(2024) == 52
    assert weeks_in_iso_year(2026) == 53


def test_is_long_year():
    assert is_long_year(2020) is True
    assert is_long_year(2021) is False


def test_week_start():
    monday = week_start(1, 2024)
    assert monday.weekday() == 0
    assert monday.isoformat() == "2024-01-01"


def test_week_start_long_year():
    monday = week_start(53, 2020)
    assert monday.isoformat() == "2020-12-28"


def test_week_start_out_of_range():
    try:
        week_start(54, 2021)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_week_range():
    start, end = week_range(1, 2024)
    assert start.isoformat() == "2024-01-01"
    assert end.isoformat() == "2024-01-07"


def test_dates_of_week():
    days = dates_of_week(1, 2024)
    assert len(days) == 7
    assert days[0].weekday() == 0
    assert days[-1].weekday() == 6


def test_simple_week_number():
    assert simple_week_number("2024-01-01") == 1
    assert simple_week_number("2024-01-07") == 1
    assert simple_week_number("2024-01-08") == 2


def test_simple_week_custom_start():
    got = simple_week_number("2024-01-07", first_weekday=6)
    assert got == 2


def test_weeks_between_same_year():
    assert weeks_between("2024-01-01", "2024-01-15") == 2


def test_weeks_between_years():
    assert weeks_between("2024-12-23", "2025-01-06") == 2


def test_quarter_of():
    assert quarter_of("2024-01-15") == 1
    assert quarter_of("2024-06-30") == 2
    assert quarter_of("2024-12-01") == 4
