"""luna_date_diff — فروق التواريخ بأيام وأشهر وسنوات.

بدون datetime؛ حسابات يوليانية يدوية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

DAYS_IN_MONTH = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)


def is_leap(year):
    "هل السنة كبيسة؟"
    year = int(year)
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


def days_in_month(year, month):
    "عدد أيام شهر."
    year = int(year)
    month = int(month)
    if month < 1 or month > 12:
        raise ValueError("bad month: " + str(month))
    if month == 2 and is_leap(year):
        return 29
    return DAYS_IN_MONTH[month - 1]


def validate_date(year, month, day):
    "يتحقق من صحة تاريخ."
    year, month, day = int(year), int(month), int(day)
    if month < 1 or month > 12:
        raise ValueError("bad month: " + str(month))
    if day < 1 or day > days_in_month(year, month):
        raise ValueError("bad day: " + str(day))
    return year, month, day


def to_ordinal(year, month, day):
    "رقم يولياني (عدد الأيام منذ 0001-01-01)."
    year, month, day = validate_date(year, month, day)
    y = year - 1
    days = y * 365 + y // 4 - y // 100 + y // 400
    for m in range(1, month):
        days += days_in_month(year, m)
    return days + day


def from_ordinal(ordinal):
    "يرجع (سنة، شهر، يوم) من رقم يولياني."
    ordinal = int(ordinal)
    if ordinal < 1:
        raise ValueError("bad ordinal")
    year = 1
    while True:
        year_days = 366 if is_leap(year) else 365
        if ordinal <= year_days:
            break
        ordinal -= year_days
        year += 1
    month = 1
    while ordinal > days_in_month(year, month):
        ordinal -= days_in_month(year, month)
        month += 1
    return year, month, ordinal


def diff_days(a, b):
    "فرق أيام بين تاريخين (b - a)."
    (ay, am, ad) = a
    (by, bm, bd) = b
    return to_ordinal(by, bm, bd) - to_ordinal(ay, am, ad)


def add_days(date_tuple, days):
    "يضيف أيامًا لتاريخ."
    ordinal = to_ordinal(*date_tuple) + int(days)
    return from_ordinal(ordinal)


def diff_months(a, b):
    "فرق أشهر تقريبي (شهر كامل عند تجاوز اليوم)."
    ay, am, ad = a
    by, bm, bd = b
    validate_date(ay, am, ad)
    validate_date(by, bm, bd)
    months = (by - ay) * 12 + (bm - am)
    if bd < ad and months > 0:
        months -= 1
    return months


def add_months(date_tuple, months):
    "يضيف أشهرًا مع قصر اليوم الأخير."
    year, month, day = date_tuple
    total = (int(month) - 1) + int(months)
    year += total // 12
    month = total % 12 + 1
    day = min(int(day), days_in_month(year, month))
    return year, month, day


def age_in_years(birth, on_date):
    "العمر بالسنوات الكاملة."
    by, bm, bd = birth
    oy, om, od = on_date
    validate_date(by, bm, bd)
    validate_date(oy, om, od)
    years = oy - by
    if (om, od) < (bm, bd):
        years -= 1
    return max(0, years)


def weekdays_between(a, b, include_end=False):
    "عدد أيام العمل بين تاريخين."
    start = to_ordinal(*a)
    end = to_ordinal(*b)
    if include_end:
        end += 1
    if end < start:
        start, end = end, start
    count = 0
    for ordinal in range(start, end):
        weekday = (ordinal + 6) % 7
        if weekday < 5:
            count += 1
    return count


def same_month(a, b):
    "هل التاريخان في نفس الشهر؟"
    return a[0] == b[0] and a[1] == b[1]


def quarter_of(date_tuple):
    "الربع السنوي 1..4."
    month = int(date_tuple[1])
    if month < 1 or month > 12:
        raise ValueError("bad month")
    return (month - 1) // 3 + 1


__all__ = [
    "DAYS_IN_MONTH", "is_leap", "days_in_month", "validate_date",
    "to_ordinal", "from_ordinal", "diff_days", "add_days", "diff_months",
    "add_months", "age_in_years", "weekdays_between", "same_month",
    "quarter_of",
]
