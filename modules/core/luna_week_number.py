"""luna_week_number — أرقام الأسابيع: ISO وأنماط بديلة.

حساب أسبوع السنة بمعيار ISO 8601 وبدائل. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import datetime as _datetime


def iso_week(date):
    "رقم أسبوع ISO ورقم سنة ISO."
    if isinstance(date, str):
        date = parse_date(date)
    iso = date.isocalendar()
    return {"week": iso[1], "iso_year": iso[0], "weekday": iso[2]}


def parse_date(text):
    "يحلل تاريخ YYYY-MM-DD."
    try:
        return _datetime.date.fromisoformat(str(text or "").strip())
    except ValueError:
        raise ValueError("invalid date: " + str(text))


def weeks_in_iso_year(year):
    "عدد أسابيع سنة ISO (52 أو 53)."
    year = int(year)
    week, iso_year = _datetime.date(year, 12, 28).isocalendar()[1:3]
    return week


def is_long_year(year):
    "هل السنة 53 أسبوعًا؟"
    return weeks_in_iso_year(int(year)) == 53


def week_start(week, iso_year):
    "تاريخ اثنين أسبوع ISO."
    week, iso_year = int(week), int(iso_year)
    if week < 1 or week > weeks_in_iso_year(iso_year):
        raise ValueError("week out of range: " + str(week))
    jan4 = _datetime.date(iso_year, 1, 4)
    first_week_monday = jan4 - _datetime.timedelta(days=jan4.isocalendar()[2] - 1)
    return first_week_monday + _datetime.timedelta(weeks=week - 1)


def week_range(week, iso_year):
    "بداية ونهاية أسبوع ISO."
    start = week_start(week, iso_year)
    return start, start + _datetime.timedelta(days=6)


def simple_week_number(date, first_weekday=0):
    "رقم أسبوع بسيط (الأسبوع الأول يحوي 1 يناير)."
    if isinstance(date, str):
        date = parse_date(date)
    first_weekday = int(first_weekday)
    if not 0 <= first_weekday <= 6:
        raise ValueError("first_weekday must be 0..6")
    jan1 = _datetime.date(date.year, 1, 1)
    offset = (jan1.weekday() - first_weekday) % 7
    first_week_start = jan1 - _datetime.timedelta(days=offset)
    return (date - first_week_start).days // 7 + 1


def dates_of_week(week, iso_year):
    "تواريخ أيام أسبوع ISO السبعة."
    start, end = week_range(week, iso_year)
    out = []
    current = start
    while current <= end:
        out.append(current)
        current += _datetime.timedelta(days=1)
    return out


def weeks_between(start_date, end_date):
    "عدد أسابيع ISO بين تاريخين (فارق أرقام الأسابيع)."
    a = iso_week(start_date)
    b = iso_week(end_date)
    if a["iso_year"] == b["iso_year"]:
        return b["week"] - a["week"]
    total = weeks_in_iso_year(a["iso_year"]) - a["week"]
    for year in range(a["iso_year"] + 1, b["iso_year"]):
        total += weeks_in_iso_year(year)
    return total + b["week"]


def quarter_of(date):
    "ربع السنة."
    if isinstance(date, str):
        date = parse_date(date)
    return (date.month - 1) // 3 + 1


__all__ = [
    "iso_week", "parse_date", "weeks_in_iso_year", "is_long_year",
    "week_start", "week_range", "simple_week_number", "dates_of_week",
    "weeks_between", "quarter_of",
]
