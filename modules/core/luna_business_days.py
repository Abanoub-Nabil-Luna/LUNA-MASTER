"""luna_business_days — أيام العمل: عدّ، إضافة، عطلات، ومواعيد استحقاق.

عطلات أسبوعية قابلة للضبط (جمعة/سبت افتراضيًا) وقائمة عطلات رسمية.
مكتبة قياسية فقط، بلا اعتماديات. جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import datetime as _dt

DEFAULT_WEEKEND = {4, 5}


def _norm(day):
    return day if isinstance(day, _dt.date) else _dt.date.fromisoformat(str(day))


def is_business_day(day, weekend=DEFAULT_WEEKEND, holidays=()):
    "هل يوم عمل (ليس من نهاية الأسبوع وليس عطلة رسمية)؟"
    day = _norm(day)
    if day.weekday() in weekend:
        return False
    return day not in set(holidays)


def next_business_day(day, weekend=DEFAULT_WEEKEND, holidays=()):
    "أول يوم عمل بعد اليوم المعطى."
    cursor = _norm(day) + _dt.timedelta(days=1)
    guard = 0
    while not is_business_day(cursor, weekend, holidays):
        cursor += _dt.timedelta(days=1)
        guard += 1
        if guard > 3660:
            raise ValueError("no business day found within 10 years")
    return cursor


def previous_business_day(day, weekend=DEFAULT_WEEKEND, holidays=()):
    "آخر يوم عمل قبل اليوم المعطى."
    cursor = _norm(day) - _dt.timedelta(days=1)
    guard = 0
    while not is_business_day(cursor, weekend, holidays):
        cursor -= _dt.timedelta(days=1)
        guard += 1
        if guard > 3660:
            raise ValueError("no business day found within 10 years")
    return cursor


def add_business_days(day, count, weekend=DEFAULT_WEEKEND, holidays=()):
    "يضيف عدد أيام عمل (سالب للخلف)."
    if count == 0:
        return _norm(day)
    step = _dt.timedelta(days=1 if count > 0 else -1)
    remaining = abs(int(count))
    cursor = _norm(day)
    guard = 0
    while remaining:
        cursor += step
        if is_business_day(cursor, weekend, holidays):
            remaining -= 1
        guard += 1
        if guard > 36600:
            raise ValueError("too many iterations")
    return cursor


def count_business_days(start, end, weekend=DEFAULT_WEEKEND, holidays=()):
    "عدد أيام العمل بين تاريخين شاملًا الطرفين."
    a = _norm(start)
    b = _norm(end)
    if a > b:
        a, b = b, a
    holiday_set = set(holidays)
    count = 0
    cursor = a
    while cursor <= b:
        if cursor.weekday() not in weekend and cursor not in holiday_set:
            count += 1
        cursor += _dt.timedelta(days=1)
    return count


def business_days_list(start, end, weekend=DEFAULT_WEEKEND, holidays=()):
    "قائمة أيام العمل بين تاريخين شاملًا."
    a = _norm(start)
    b = _norm(end)
    holiday_set = set(holidays)
    out = []
    cursor = a
    while cursor <= b:
        if cursor.weekday() not in weekend and cursor not in holiday_set:
            out.append(cursor)
        cursor += _dt.timedelta(days=1)
    return out


def due_date(day, sla_days, weekend=DEFAULT_WEEKEND, holidays=()):
    "موعد استحقاق بعد عدد أيام عمل (آخر يوم عمل محسوب)."
    return add_business_days(day, sla_days, weekend, holidays)


def weekends_between(start, end, weekend=DEFAULT_WEEKEND):
    "قائمة أيام نهاية الأسبوع داخل نطاق."
    a = _norm(start)
    b = _norm(end)
    out = []
    cursor = a
    while cursor <= b:
        if cursor.weekday() in weekend:
            out.append(cursor)
        cursor += _dt.timedelta(days=1)
    return out


__all__ = [
    "DEFAULT_WEEKEND", "is_business_day", "next_business_day",
    "previous_business_day", "add_business_days", "count_business_days",
    "business_days_list", "due_date", "weekends_between",
]
