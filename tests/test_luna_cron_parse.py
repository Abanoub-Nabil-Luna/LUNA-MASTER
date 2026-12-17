"""اختبارات luna_cron_parse — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_cron_parse import (
    describe,
    matches,
    next_minute_values,
    parse,
    parse_field,
    validate,
)


def test_parse_star():
    fields = parse("* * * * *")
    assert fields["minute"] == set(range(60))
    assert fields["weekday"] == set(range(7))


def test_parse_single():
    fields = parse("30 4 * * *")
    assert fields["minute"] == {30}
    assert fields["hour"] == {4}


def test_parse_range_step():
    assert parse_field("10-30/5", "minute") == {10, 15, 20, 25, 30}


def test_parse_list():
    assert parse_field("1,15,59", "minute") == {1, 15, 59}


def test_parse_month_names():
    assert parse_field("jan-mar", "month") == {1, 2, 3}


def test_parse_weekday_names():
    assert parse_field("mon,wed,fri", "weekday") == {1, 3, 5}


def test_parse_weekday_seven_is_sunday():
    assert parse_field("7", "weekday") == {0}
    assert parse_field("sun", "weekday") == {0}


def test_parse_bad_field_count():
    for bad in ["* * * *", "* * * * * *"]:
        try:
            parse(bad)
            assert False, "expected ValueError for " + bad
        except ValueError:
            pass


def test_parse_bad_values():
    for bad in ["60 * * * *", "* 24 * * *", "* * 0 * *", "* * * 13 *"]:
        try:
            parse(bad)
            assert False, "expected ValueError for " + bad
        except ValueError:
            pass


def test_validate():
    assert validate("*/5 * * * *") is True
    assert validate("99 * * * *") is False
    assert validate("not cron") is False


def test_matches_every_five():
    assert matches("*/5 * * * *", 0, 10, 1, 1, 1) is True
    assert matches("*/5 * * * *", 3, 10, 1, 1, 1) is False


def test_matches_daily():
    assert matches("30 4 * * *", 30, 4, 15, 6, 3) is True
    assert matches("30 4 * * *", 31, 4, 15, 6, 3) is False


def test_matches_day_or_weekday_logic():
    expr = "* * 13 * fri"
    assert matches(expr, 0, 0, 13, 1, 2) is True
    assert matches(expr, 0, 0, 15, 1, 5) is True
    assert matches(expr, 0, 0, 15, 1, 2) is False


def test_describe():
    assert describe("* * * * *") == "كل دقيقة"
    assert describe("30 4 * * *") == "يوميًا عند 04:30"


def test_next_minute_values():
    out = next_minute_values("0 3,5 * * *", limit=3)
    assert out == [(3, 0), (5, 0)]
