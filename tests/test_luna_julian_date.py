"""اختبارات luna_julian_date — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_julian_date import (
    date_to_jd,
    day_of_year_to_jd,
    from_julian,
    from_mjd,
    jd_to_date,
    jd_to_unix,
    jd_weekday,
    julian_day_number,
    to_julian,
    to_mjd,
    unix_to_jd,
)


def test_known_julian_dates():
    assert abs(to_julian(2000, 1, 1, 12) - 2451545.0) < 1e-9
    assert abs(to_julian(1970, 1, 1) - 2440587.5) < 1e-9
    assert abs(to_julian(1900, 1, 1) - 2415020.5) < 1e-9


def test_roundtrip_date():
    parts = from_julian(to_julian(2024, 2, 29, 15, 30, 45))
    assert parts["year"] == 2024
    assert parts["month"] == 2
    assert parts["day"] == 29
    assert parts["hour"] == 15
    assert parts["minute"] == 30
    assert parts["second"] == 45


def test_to_julian_bad_month():
    try:
        to_julian(2024, 13, 1)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_date_to_jd():
    import datetime as dt
    assert date_to_jd(dt.date(2000, 1, 1)) == 2451544.5
    assert date_to_jd("2024-01-01") == date_to_jd(dt.date(2024, 1, 1))


def test_jd_to_date():
    d = jd_to_date(2451544.5)
    assert (d.year, d.month, d.day) == (2000, 1, 1)


def test_mjd_roundtrip():
    jd = 2451545.0
    assert from_mjd(to_mjd(jd)) == jd


def test_mjd_value():
    assert to_mjd(2451545.0) == 51544.5


def test_unix_roundtrip():
    for seconds in [0, 86400, 1600000000]:
        assert jd_to_unix(unix_to_jd(seconds)) == seconds


def test_unix_to_jd_epoch():
    assert unix_to_jd(0) == 2440587.5


def test_day_of_year_to_jd():
    jd = day_of_year_to_jd(2024, 1)
    assert jd_to_date(jd).isoformat() == "2024-01-01"
    jd2 = day_of_year_to_jd(2024, 60)
    assert jd_to_date(jd2).isoformat() == "2024-02-29"


def test_day_of_year_range():
    try:
        day_of_year_to_jd(2024, 0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_jd_weekday():
    # 2024-01-01 اثنين
    assert jd_weekday(date_to_jd("2024-01-01")) == 0
    # 2024-01-06 سبت
    assert jd_weekday(date_to_jd("2024-01-06")) == 5


def test_julian_day_number():
    assert julian_day_number(2000, 1, 1) == 2451545
