"""luna_week_range — نطاقات أسابيع وشهور.

توليد فواصل زمنية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import datetime as _dt


def days_between(start, end):
        "عدد الأيام بين تاريخين شاملين."
        start = _parse(start)
        end = _parse(end)
        if end < start:
                raise ValueError("end before start")
        return (end - start).days + 1


def _parse(value):
        "تحليل تاريخ أو نص."
        if isinstance(value, _dt.date):
                return value
        return _dt.date.fromisoformat(str(value))


def week_bounds(start, count):
        "حدود أسابيع متتالية."
        start = _parse(start)
        offset = start.weekday()
        first = start - _dt.timedelta(days=offset)
        out = []
        for index in range(int(count)):
            begin = first + _dt.timedelta(weeks=index)
            out.append((begin, begin + _dt.timedelta(days=6)))
        return out


def month_bounds(year, month):
        "بداية ونهاية شهر."
        year = int(year)
        month = int(month)
        if not (1 <= month <= 12):
                raise ValueError("month must be 1..12")
        start = _dt.date(year, month, 1)
        if month == 12:
            end = _dt.date(year, 12, 31)
        else:
            end = _dt.date(year, month + 1, 1) - _dt.timedelta(days=1)
        return (start, end)


def split_range(start, end, parts):
        "يقسم نطاقًا إلى أجزاء متساوية تقريبًا."
        start = _parse(start)
        end = _parse(end)
        if end < start:
                raise ValueError("end before start")
        parts = int(parts)
        if parts <= 0:
                raise ValueError("parts must be positive")
        total = (end - start).days + 1
        chunk, extra = divmod(total, parts)
        out = []
        cursor = start
        for index in range(parts):
            span = chunk + (1 if index < extra else 0)
            piece_end = cursor + _dt.timedelta(days=span - 1)
            out.append((cursor, piece_end))
            cursor = piece_end + _dt.timedelta(days=1)
        return out


def count_weekdays(start, end, weekdays=(0, 1, 2, 3, 4)):
        "يعد أيام محددة في نطاق."
        start = _parse(start)
        end = _parse(end)
        if end < start:
                raise ValueError("end before start")
        wanted = set(int(w) for w in weekdays)
        count = 0
        current = start
        while current <= end:
            if current.weekday() in wanted:
                count += 1
            current += _dt.timedelta(days=1)
        return count


__all__ = [
        "days_between", "week_bounds", "month_bounds", "split_range",
        "count_weekdays",
]
