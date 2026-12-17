"""اختبارات luna_date_parsing_lite — دفعة w6."""
import os
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_date_parsing_lite import (
    add_days,
    date_diff_days,
    days_in_month,
    format_iso_date,
    is_leap_year,
    parse_iso_date,
)


def test_parse():
    assert parse_iso_date("2024-01-15") == date(2024, 1, 15)
    try:
        parse_iso_date("15/01/2024")
        assert False
    except ValueError:
        pass


def test_format():
    assert format_iso_date(date(2024, 1, 5)) == "2024-01-05"


def test_leap():
    assert is_leap_year(2024) is True
    assert is_leap_year(1900) is False
    assert is_leap_year(2000) is True
    assert is_leap_year(2023) is False


def test_days_in_month():
    assert days_in_month(2024, 2) == 29
    assert days_in_month(2023, 2) == 28
    assert days_in_month(2023, 4) == 30
    assert days_in_month(2023, 1) == 31
    try:
        days_in_month(2023, 13)
        assert False
    except ValueError:
        pass


def test_diff_and_add():
    assert date_diff_days("2024-01-01", "2024-01-31") == 30
    assert add_days(date(2024, 1, 30), 3) == date(2024, 2, 2)
    assert add_days("2024-12-31", 1) == date(2025, 1, 1)
