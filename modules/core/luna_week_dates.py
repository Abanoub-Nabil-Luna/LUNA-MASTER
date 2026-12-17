"""luna_week_dates — أدوات أسبوع ISO.

أرقام أسابيع وأيام. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import datetime as _dt


def iso_week_number(date_value):
        "رقم أسبوع ISO."
        if isinstance(date_value, str):
                date_value = _dt.date.fromisoformat(date_value)
        return date_value.isocalendar()[1]


def iso_year(date_value):
        "سنة ISO."
        if isinstance(date_value, str):
                date_value = _dt.date.fromisoformat(date_value)
        return date_value.isocalendar()[0]


def week_start(date_value):
        "بداية الأسبوع (الاثنين)."
        if isinstance(date_value, str):
                date_value = _dt.date.fromisoformat(date_value)
        offset = date_value.weekday()
        return date_value - _dt.timedelta(days=offset)


def week_dates(date_value):
        "أيام الأسبوع كاملة."
        start = week_start(date_value)
        return [start + _dt.timedelta(days=i) for i in range(7)]


def week_range_text(date_value, separator=" - "):
        "نطاق الأسبوع نصًا."
        days = week_dates(date_value)
        fmt = "%Y-%m-%d"
        return days[0].strftime(fmt) + separator + days[-1].strftime(fmt)


def weeks_in_year(year):
        "عدد أسابيع السنة (52 أو 53)."
        last_day = _dt.date(int(year), 12, 28)
        return last_day.isocalendar()[1]


def date_from_week(year, week, weekday=1):
        "تاريخ من سنة وأسبوع ويوم ISO."
        if not (1 <= int(week) <= 53):
                raise ValueError("week must be 1..53")
        if not (1 <= int(weekday) <= 7):
                raise ValueError("weekday must be 1..7")
        fourth = _dt.date(int(year), 1, 4)
        start = week_start(fourth)
        return start + _dt.timedelta(weeks=int(week) - 1, days=int(weekday) - 1)


def next_week(date_value):
        "نفس اليوم في الأسبوع التالي."
        if isinstance(date_value, str):
                date_value = _dt.date.fromisoformat(date_value)
        return date_value + _dt.timedelta(weeks=1)


def previous_week(date_value):
        "نفس اليوم في الأسبوع السابق."
        if isinstance(date_value, str):
                date_value = _dt.date.fromisoformat(date_value)
        return date_value - _dt.timedelta(weeks=1)


__all__ = [
        "iso_week_number", "iso_year", "week_start", "week_dates",
        "week_range_text", "weeks_in_year", "date_from_week",
        "next_week", "previous_week",
]
