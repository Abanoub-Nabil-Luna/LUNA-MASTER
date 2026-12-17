"""luna_iso_week_date — أسبوع ISO.

حسابات أسبوع ISO 8601. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations
from datetime import date, timedelta


def iso_week(value):
        "يعيد (سنة, أسبوع, يوم) ISO."
        if isinstance(value, str):
                value = date.fromisoformat(value)
        year, week, weekday = value.isocalendar()
        return year, week, weekday


def week_start(value):
        "بداية الأسبوع ISO (الاثنين)."
        if isinstance(value, str):
                value = date.fromisoformat(value)
        _, _, weekday = value.isocalendar()
        return value - timedelta(days=weekday - 1)


def week_end(value):
        "نهاية الأسبوع ISO (الأحد)."
        return week_start(value) + timedelta(days=6)


def weeks_in_year(year):
        "عدد أسابيع سنة ISO."
        return date(year, 12, 28).isocalendar()[1]


def week_range(year, week):
        "مدى أسبوع ISO كزوج تواريخ."
        if week < 1 or week > weeks_in_year(year):
                raise ValueError("bad week")
        fourth = date(year, 1, 4)
        start = week_start(fourth) + timedelta(weeks=week - 1)
        return start, start + timedelta(days=6)


__all__ = [
        "iso_week", "week_start", "week_end", "weeks_in_year", "week_range",
]
