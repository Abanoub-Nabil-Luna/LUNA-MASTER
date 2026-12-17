"""اختبارات luna_duration_parse — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_duration_parse import (
    format_clock,
    format_compact,
    format_iso8601,
    parse_compact,
    parse_hhmmss,
    parse_iso8601,
    round_to_unit,
    split_work_rest,
)


def test_parse_compact():
    assert parse_compact("1h30m") == 5400
    assert parse_compact("2d") == 172800
    assert parse_compact("45s") == 45
    assert parse_compact("1w") == 604800


def test_parse_compact_arabic():
    assert parse_compact("1ساعة30دقيقة") == 5400
    assert parse_compact("2د") == 120


def test_parse_compact_bad():
    for bad in ["", "abc", "5x"]:
        try:
            parse_compact(bad)
            assert False, "expected ValueError for " + bad
        except ValueError:
            pass


def test_parse_iso8601():
    assert parse_iso8601("PT1H30M") == 5400
    assert parse_iso8601("P2D") == 172800
    assert parse_iso8601("PT45S") == 45
    assert parse_iso8601("P1W") == 604800


def test_parse_iso8601_bad():
    for bad in ["", "1H", "PT"]:
        try:
            parse_iso8601(bad)
            assert False, "expected ValueError for " + bad
        except ValueError:
            pass


def test_parse_hhmmss():
    assert parse_hhmmss("01:30:00") == 5400
    assert parse_hhmmss("45:30") == 2730
    assert parse_hhmmss("30") == 30


def test_parse_hhmmss_bad():
    try:
        parse_hhmmss("a:b")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_format_compact():
    assert format_compact(5400) == "1h30m"
    assert format_compact(0) == "0s"
    assert format_compact(45) == "45s"


def test_format_iso8601():
    assert format_iso8601(5400) == "PT1H30M"
    assert format_iso8601(172800) == "P2D"
    assert format_iso8601(0) == "PT0S"


def test_roundtrip_compact():
    for seconds in (60, 3600, 5400, 172800, 604800):
        assert parse_compact(format_compact(seconds)) == seconds


def test_format_clock():
    assert format_clock(5400) == "01:30:00"
    assert format_clock(90, show_hours=False) == "01:30"
    assert format_clock(0) == "00:00:00"


def test_round_to_unit():
    assert round_to_unit(95, "m") == 120
    assert round_to_unit(44, "m") == 60


def test_round_to_unit_bad():
    try:
        round_to_unit(60, "x")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_split_work_rest():
    out = split_work_rest(3600, 1500, 300)
    kinds = [k for k, _ in out]
    assert kinds == ["work", "rest", "work", "rest", "work", "rest", "work", "rest"]
    total = sum(v for _, v in out)
    assert total == 3600


def test_split_bad_args():
    try:
        split_work_rest(100, 0, 10)
        assert False, "expected ValueError"
    except ValueError:
        pass
