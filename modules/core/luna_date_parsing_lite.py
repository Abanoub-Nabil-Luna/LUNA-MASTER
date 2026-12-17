"""luna_date_parsing_lite — قارئ تواريخ.

تفكيك تواريخ نصية صارمة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations
from datetime import date


def parse_iso_date(text):
        "يقرأ تاريخ ISO (YYYY-MM-DD) صارمًا."
        text = str(text).strip()
        parts = text.split("-")
        if len(parts) != 3:
                raise ValueError("bad format")
        year, month, day = (int(p) for p in parts)
        return date(year, month, day)


def format_iso_date(value):
        "يكتب تاريخًا بصيغة ISO."
        return value.strftime("%Y-%m-%d")


def is_leap_year(year):
        "هل السنة كبيسة؟"
        year = int(year)
        return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


def days_in_month(year, month):
        "عدد أيام شهر."
        year = int(year)
        month = int(month)
        if not 1 <= month <= 12:
                raise ValueError("month must be 1..12")
        if month == 2:
                return 29 if is_leap_year(year) else 28
        if month in (4, 6, 9, 11):
                return 30
        return 31


def date_diff_days(a, b):
        "فرق أيام بين تاريخين."
        if isinstance(a, str):
                a = parse_iso_date(a)
        if isinstance(b, str):
                b = parse_iso_date(b)
        return (b - a).days


def add_days(value, days):
        "يضيف أيامًا لتاريخ."
        if isinstance(value, str):
                value = parse_iso_date(value)
        from datetime import timedelta
        return value + timedelta(days=int(days))


__all__ = [
        "parse_iso_date", "format_iso_date", "is_leap_year",
        "days_in_month", "date_diff_days", "add_days",
]
