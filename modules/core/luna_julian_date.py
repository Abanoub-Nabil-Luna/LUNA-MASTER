"""luna_julian_date — التواريخ اليوليانية واليوم المعدل.

تحويلات دقيقة بين Gregorian وJD/MJD. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import datetime as _datetime

_JD_UNIX_OFFSET = 2440587.5


def to_julian(year, month, day, hour=0, minute=0, second=0.0):
    "تاريخ يولياني من مكونات غريغورية."
    year, month, day = int(year), int(month), int(day)
    if month < 1 or month > 12:
        raise ValueError("month out of range: " + str(month))
    a = (14 - month) // 12
    y = year + 4800 - a
    m = month + 12 * a - 3
    jdn = day + (153 * m + 2) // 5 + 365 * y + y // 4 - y // 100 + y // 400 - 32045
    fraction = (int(hour) * 3600 + int(minute) * 60 + float(second)) / 86400.0
    return jdn - 0.5 + fraction


def from_julian(jd):
    "مكونات غريغورية من تاريخ يولياني."
    jd = float(jd)
    z = int(jd + 0.5)
    fraction = jd + 0.5 - z
    alpha = int((z - 1867216.25) / 36524.25)
    a = z + 1 + alpha - alpha // 4
    b = a + 1524
    c = int((b - 122.1) / 365.25)
    d = int(365.25 * c)
    e = int((b - d) / 30.6001)
    day = b - d - int(30.6001 * e)
    month = e - 1 if e < 14 else e - 13
    year = c - 4715 if month > 2 else c - 4716
    total_seconds = round(fraction * 86400)
    hour = total_seconds // 3600
    minute = (total_seconds % 3600) // 60
    second = total_seconds % 60
    return {
        "year": year, "month": month, "day": day,
        "hour": hour, "minute": minute, "second": second,
    }


def date_to_jd(date):
    "من date/timestamp نصي."
    if isinstance(date, str):
        date = _datetime.date.fromisoformat(date.strip())
    if isinstance(date, _datetime.datetime):
        date = date.date()
    return to_julian(date.year, date.month, date.day)


def jd_to_date(jd):
    "كائن date من JD."
    parts = from_julian(float(jd))
    return _datetime.date(parts["year"], parts["month"], parts["day"])


def to_mjd(jd):
    "تاريخ يولياني معدل (MJD)."
    return round(float(jd) - 2400000.5, 6)


def from_mjd(mjd):
    "JD من MJD."
    return float(mjd) + 2400000.5


def unix_to_jd(seconds):
    "طابع يونكس إلى JD."
    return float(seconds) / 86400.0 + _JD_UNIX_OFFSET


def jd_to_unix(jd):
    "JD إلى طابع يونكس."
    return round((float(jd) - _JD_UNIX_OFFSET) * 86400)


def day_of_year_to_jd(year, day_of_year):
    "JD من يوم السنة."
    day_of_year = int(day_of_year)
    if day_of_year < 1 or day_of_year > 366:
        raise ValueError("day_of_year out of range")
    base = _datetime.date(year, 1, 1) + _datetime.timedelta(days=day_of_year - 1)
    return date_to_jd(base)


def jd_weekday(jd):
    "يوم الأسبوع (0=اثنين) من JD."
    return int(float(jd) + 1.5) % 7


def julian_day_number(year, month, day):
    "رقم اليوم اليولياني الصحيح (ظهرًا)."
    return int(to_julian(year, month, day) + 0.5)


__all__ = [
    "to_julian", "from_julian", "date_to_jd", "jd_to_date", "to_mjd",
    "from_mjd", "unix_to_jd", "jd_to_unix", "day_of_year_to_jd",
    "jd_weekday", "julian_day_number",
]
