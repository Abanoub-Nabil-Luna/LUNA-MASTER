"""luna_date_range — توليد نطاقات تواريخ وقوائم.

أيام وأشهر وشبكات تقويم. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

from modules.core.luna_date_diff import (
    add_days,
    days_in_month,
    is_leap,
    to_ordinal,
    validate_date,
)


def date_range(start, end, step_days=1):
    "كل التواريخ من البداية للنهاية (شاملة)."
    step_days = int(step_days)
    if step_days <= 0:
        raise ValueError("step must be positive")
    validate_date(*start)
    validate_date(*end)
    out = []
    current = start
    while current <= end:
        out.append(current)
        current = add_days(current, step_days)
    return out


def month_range(start_year, start_month, count):
    "أزواج (سنة، شهر) لعدد أشهر."
    start_year = int(start_year)
    start_month = int(start_month)
    count = int(count)
    if count < 0:
        raise ValueError("count must be >= 0")
    if start_month < 1 or start_month > 12:
        raise ValueError("bad month")
    out = []
    year, month = start_year, start_month
    for _ in range(count):
        out.append((year, month))
        month += 1
        if month > 12:
            month = 1
            year += 1
    return out


def calendar_month(year, month, start_weekday=6):
    "شبكة شهر: أسابيع بقوائم (0 = فراغ)."
    validate_date(year, month, 1)
    start_weekday = int(start_weekday)
    if start_weekday < 0 or start_weekday > 6:
        raise ValueError("bad start weekday")
    weekday = (to_ordinal(year, month, 1) + 6) % 7
    offset = (weekday - start_weekday) % 7
    weeks = []
    week = [0] * offset
    for day in range(1, days_in_month(year, month) + 1):
        week.append(day)
        if len(week) == 7:
            weeks.append(week)
            week = []
    if week:
        week.extend([0] * (7 - len(week)))
        weeks.append(week)
    return weeks


def weekly_slots(start, count, step_days=7):
    "حصص أسبوعية من تاريخ."
    count = int(count)
    if count < 0:
        raise ValueError("count must be >= 0")
    return [add_days(start, i * int(step_days)) for i in range(count)]


def days_in_year(year):
    "365 أو 366."
    year = int(year)
    return 366 if is_leap(year) else 365


def year_dates(year):
    "كل أيام السنة."
    year = int(year)
    out = []
    current = (year, 1, 1)
    for _ in range(days_in_year(year)):
        out.append(current)
        current = add_days(current, 1)
    return out


def first_last_of_month(year, month):
    "(أول يوم، آخر يوم)."
    validate_date(year, month, 1)
    return (int(year), int(month), 1), (int(year), int(month), days_in_month(year, month))


def weekends_in_month(year, month):
    "أيام السبت والأحد في شهر."
    first, last = first_last_of_month(year, month)
    out = []
    current = first
    while current <= last:
        weekday = (to_ordinal(*current) + 6) % 7
        if weekday >= 5:
            out.append(current)
        current = add_days(current, 1)
    return out


def business_days(start, end, holidays=None):
    "أيام عمل مستثنيًا العطل المحددة."
    holidays = set(holidays or [])
    out = []
    current = start
    while current <= end:
        weekday = (to_ordinal(*current) + 6) % 7
        if weekday < 5 and current not in holidays:
            out.append(current)
        current = add_days(current, 1)
    return out


__all__ = [
    "date_range", "month_range", "calendar_month", "weekly_slots",
    "days_in_year", "year_dates", "first_last_of_month",
    "weekends_in_month", "business_days",
]
