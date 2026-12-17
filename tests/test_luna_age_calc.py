"""اختبارات luna_age_calc — دفعة w6."""
import datetime as dt
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_age_calc import (
    age_breakdown,
    age_days,
    age_group_label,
    age_months_total,
    age_years,
    days_until_birthday,
    diff_breakdown,
    humanize_age,
    is_birthday,
    next_birthday,
)


def test_age_breakdown_exact_years():
    assert age_breakdown("2000-01-15", "2026-01-15") == (26, 0, 0)


def test_age_breakdown_months_days():
    assert age_breakdown("2000-01-15", "2026-03-20") == (26, 2, 5)


def test_age_breakdown_month_borrow():
    assert age_breakdown("2000-01-31", "2026-03-01") == (26, 1, 1)


def test_age_breakdown_before_birth_raises():
    try:
        age_breakdown("2000-01-15", "1999-01-15")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_age_years_months_days():
    assert age_years("1990-06-01", "2026-06-01") == 36
    assert age_months_total("1990-06-01", "2026-07-01") == 36 * 12 + 1
    assert age_days("2026-01-01", "2026-01-31") == 30


def test_is_birthday():
    assert is_birthday("1990-06-01", "2026-06-01") is True
    assert is_birthday("1990-06-01", "2026-06-02") is False


def test_is_birthday_feb29_non_leap():
    assert is_birthday("2000-02-29", "2026-02-28") is True
    assert is_birthday("2000-02-29", "2028-02-29") is True


def test_next_birthday_same_day():
    assert next_birthday("1990-06-01", "2026-06-01") == dt.date(2027, 6, 1)


def test_next_birthday_future():
    assert next_birthday("1990-06-01", "2026-01-01") == dt.date(2026, 6, 1)


def test_days_until_birthday():
    assert days_until_birthday("1990-01-10", "2026-01-05") == 5


def test_age_group_labels():
    assert age_group_label("2020-01-01", "2026-01-01") == "طفل"
    assert age_group_label("2012-01-01", "2026-01-01") == "مراهق"
    assert age_group_label("2000-01-01", "2026-01-01") == "شاب"
    assert age_group_label("1975-01-01", "2026-01-01") == "بالغ"
    assert age_group_label("1950-01-01", "2026-01-01") == "كبير"


def test_diff_breakdown_symmetry():
    years, months, days = diff_breakdown("2025-01-10", "2026-02-15")
    assert (years, months, days) == (1, 1, 5)


def test_humanize_age():
    text = humanize_age("2000-01-15", "2026-01-15")
    assert text == "26 سنة"
    text2 = humanize_age("2000-01-15", "2026-02-20")
    assert "1 شهر" in text2
    assert "5 يوم" in text2
