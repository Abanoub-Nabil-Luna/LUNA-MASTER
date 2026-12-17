"""luna_day_of_year — فهرسة أيام السنة وأرقام الأسابيع.

يوم في السنة، أسبوع ISO مبسط. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

from modules.core.luna_date_diff import (
    days_in_month,
    is_leap,
    to_ordinal,
    validate_date,
)


def day_of_year(year, month, day):
    "ترتيب اليوم داخل سنته 1..365/366."
    year, month, day = validate_date(year, month, day)
    return to_ordinal(year, month, day) - to_ordinal(year, 1, 1) + 1


def from_day_of_year(year, day_number):
    "يرجع (شهر، يوم) من رقم اليوم."
    year = int(year)
    day_number = int(day_number)
    limit = 366 if is_leap(year) else 365
    if day_number < 1 or day_number > limit:
        raise ValueError("bad day number: " + str(day_number))
    month = 1
    remaining = day_number
    while remaining > days_in_month(year, month):
        remaining -= days_in_month(year, month)
        month += 1
    return month, remaining


def days_remaining(year, month, day):
    "كم يومًا يتبقى في السنة."
    year, month, day = validate_date(year, month, day)
    limit = 366 if is_leap(year) else 365
    return limit - day_of_year(year, month, day)


def iso_week_simple(year, month, day):
    "رقم أسبوع تقريبي (قسمة على 7 من أول السنة)."
    doy = day_of_year(year, month, day)
    return (doy - 1) // 7 + 1


def quarter_days(year):
    "أرقام أيام بداية كل ربع."
    return [day_of_year(year, m, 1) for m in (1, 4, 7, 10)]


def progress_of_year(year, month, day):
    "نسبة تقدم السنة 0..1."
    year, month, day = validate_date(year, month, day)
    limit = 366 if is_leap(year) else 365
    return round(day_of_year(year, month, day) / limit, 4)


def midyear_date(year):
    "تاريخ منتصف السنة تقريبًا."
    limit = 366 if is_leap(year) else 365
    return from_day_of_year(year, limit // 2)


def is_last_day_of_month(year, month, day):
    "هل اليوم آخر يوم في شهره؟"
    year, month, day = validate_date(year, month, day)
    return day == days_in_month(year, month)


def month_day_counts(year):
    "قائمة أعداد أيام أشهر السنة."
    return [days_in_month(year, m) for m in range(1, 13)]


__all__ = [
    "day_of_year", "from_day_of_year", "days_remaining", "iso_week_simple",
    "quarter_days", "progress_of_year", "midyear_date",
    "is_last_day_of_month", "month_day_counts",
]
