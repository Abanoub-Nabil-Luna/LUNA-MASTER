"""اختبارات luna_duration_format — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_duration_format import (
    between,
    breakdown,
    clock,
    compact,
    format_ar,
    format_en,
    parse,
    to_hours,
    to_minutes,
)


def test_breakdown():
    assert breakdown(0) == (0, 0, 0, 0)
    assert breakdown(90061) == (1, 1, 1, 1)
    assert breakdown(59) == (0, 0, 0, 59)


def test_breakdown_negative_raises():
    try:
        breakdown(-1)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_format_ar():
    assert format_ar(90061) == "1 يوم و 1 ساعة و 1 دقيقة و 1 ثانية"
    assert format_ar(0, skip_zero=False) == "0 ثانية"
    assert format_ar(120) == "2 دقيقة"
    assert format_ar(60) == "1 دقيقة"


def test_format_en():
    assert format_en(90061) == "1d 1h 1m 1s"
    assert format_en(3600) == "1h"
    assert format_en(0) == "0s"


def test_clock_modes():
    assert clock(3661) == "01:01:01"
    assert clock(61) == "01:01"
    assert clock(61, show_hours_if_zero=True) == "00:01:01"
    assert clock(90061) == "25:01:01"


def test_parse_units():
    assert parse("1d 2h 30m") == 86400 + 7200 + 1800
    assert parse("90s") == 90
    assert parse("2h") == 7200
    assert parse("45") == 45


def test_parse_invalid():
    for bad in ["", "abc", "5x"]:
        try:
            parse(bad)
            assert False, "expected ValueError for " + bad
        except ValueError:
            pass


def test_round_trip_parse_format_en():
    for seconds in [90, 3600, 90061, 7200]:
        text = format_en(seconds)
        assert parse(text) == seconds


def test_to_minutes_hours():
    assert to_minutes(125) == 2
    assert to_minutes(125, round_up=True) == 3
    assert to_hours(7200) == 2
    assert to_hours(7201, round_up=True) == 3


def test_between():
    assert between(100, 250) == 150
    try:
        between(250, 100)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_compact():
    assert compact(90) == "1m30s"
    assert compact(3600) == "1h"
    assert compact(3660) == "1h1m"
    assert compact(90000) == "1d1h"
    assert compact(45) == "45s"
