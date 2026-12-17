"""اختبارات luna_date_diff — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_date_diff import (
    add_days,
    add_months,
    age_in_years,
    days_in_month,
    diff_days,
    diff_months,
    from_ordinal,
    is_leap,
    quarter_of,
    same_month,
    to_ordinal,
    validate_date,
    weekdays_between,
)


def test_is_leap():
    assert is_leap(2000) is True
    assert is_leap(2024) is True
    assert is_leap(1900) is False
    assert is_leap(2023) is False


def test_days_in_month():
    assert days_in_month(2023, 1) == 31
    assert days_in_month(2023, 2) == 28
    assert days_in_month(2024, 2) == 29
    assert days_in_month(2023, 4) == 30


def test_days_in_month_bad():
    try:
        days_in_month(2023, 13)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_validate_date():
    assert validate_date(2024, 2, 29) == (2024, 2, 29)
    try:
        validate_date(2023, 2, 29)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_ordinal_roundtrip():
    for date in [(2024, 1, 1), (2023, 6, 15), (2000, 12, 31)]:
        assert from_ordinal(to_ordinal(*date)) == date


def test_ordinal_known():
    assert to_ordinal(1, 1, 1) == 1


def test_diff_days():
    assert diff_days((2024, 1, 1), (2024, 1, 31)) == 30
    assert diff_days((2023, 1, 1), (2024, 1, 1)) == 365
    assert diff_days((2024, 1, 1), (2025, 1, 1)) == 366
    assert diff_days((2024, 2, 10), (2024, 2, 1)) == -9


def test_add_days():
    assert add_days((2024, 1, 31), 1) == (2024, 2, 1)
    assert add_days((2024, 2, 28), 1) == (2024, 2, 29)
    assert add_days((2023, 2, 28), 1) == (2023, 3, 1)
    assert add_days((2024, 1, 5), -10) == (2023, 12, 26)


def test_diff_months():
    assert diff_months((2024, 1, 15), (2024, 3, 15)) == 2
    assert diff_months((2024, 1, 20), (2024, 3, 15)) == 1
    assert diff_months((2023, 6, 1), (2024, 6, 1)) == 12


def test_add_months():
    assert add_months((2024, 1, 31), 1) == (2024, 2, 29)
    assert add_months((2023, 1, 31), 1) == (2023, 2, 28)
    assert add_months((2024, 10, 15), 4) == (2025, 2, 15)


def test_age_in_years():
    assert age_in_years((2000, 5, 10), (2024, 5, 10)) == 24
    assert age_in_years((2000, 5, 10), (2024, 5, 9)) == 23
    assert age_in_years((2020, 1, 1), (2019, 1, 1)) == 0


def test_weekdays_between():
    count = weekdays_between((2024, 1, 1), (2024, 1, 7))
    assert count == 5
    assert weekdays_between((2024, 1, 6), (2024, 1, 7)) == 0


def test_same_month():
    assert same_month((2024, 3, 1), (2024, 3, 31)) is True
    assert same_month((2024, 3, 1), (2024, 4, 1)) is False


def test_quarter_of():
    assert quarter_of((2024, 1, 1)) == 1
    assert quarter_of((2024, 4, 1)) == 2
    assert quarter_of((2024, 12, 31)) == 4
