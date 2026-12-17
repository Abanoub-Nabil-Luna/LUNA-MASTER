"""اختبارات luna_cron_match — دفعة w6."""
import datetime as dt
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_cron_match import describe, format_times, matches, next_fire, parse_cron


def test_parse_star_fields():
    fields = parse_cron("* * * * *")
    assert fields["minute"] == set(range(60))
    assert fields["dow"] == set(range(7))


def test_parse_lists_and_ranges():
    fields = parse_cron("0,30 8-10 * * *")
    assert fields["minute"] == {0, 30}
    assert fields["hour"] == {8, 9, 10}


def test_parse_steps():
    fields = parse_cron("*/15 * * * *")
    assert fields["minute"] == {0, 15, 30, 45}


def test_parse_names():
    fields = parse_cron("0 0 1 jan *")
    assert fields["month"] == {1}
    fields2 = parse_cron("0 0 * * mon,fri")
    assert fields2["dow"] == {1, 5}


def test_parse_wrong_field_count():
    try:
        parse_cron("* * * *")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_parse_invalid_range():
    try:
        parse_cron("5-2 * * * *")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_matches_every_minute():
    moment = dt.datetime(2026, 1, 15, 10, 7)
    assert matches("* * * * *", moment) is True


def test_matches_specific_time():
    expr = "30 9 * * *"
    assert matches(expr, dt.datetime(2026, 1, 15, 9, 30)) is True
    assert matches(expr, dt.datetime(2026, 1, 15, 9, 31)) is False


def test_matches_weekday_filter():
    expr = "0 12 * * mon"
    monday = dt.datetime(2026, 1, 19, 12, 0)
    tuesday = dt.datetime(2026, 1, 20, 12, 0)
    assert matches(expr, monday) is True
    assert matches(expr, tuesday) is False


def test_matches_day_of_month():
    expr = "0 0 15 * *"
    assert matches(expr, dt.datetime(2026, 3, 15, 0, 0)) is True
    assert matches(expr, dt.datetime(2026, 3, 16, 0, 0)) is False


def test_matches_date_object_input():
    assert matches("0 0 * * *", dt.date(2026, 5, 5)) is True


def test_next_fire_from_known():
    after = dt.datetime(2026, 1, 15, 9, 30)
    nxt = next_fire("30 9 * * *", after)
    assert nxt == dt.datetime(2026, 1, 16, 9, 30)


def test_next_fire_same_hour():
    after = dt.datetime(2026, 1, 15, 9, 0)
    nxt = next_fire("30 9 * * *", after)
    assert nxt == dt.datetime(2026, 1, 15, 9, 30)


def test_describe_variants():
    assert describe("* * * * *") == "كل دقيقة"
    assert "8:00" in describe("0 8 * * *") or "08:00" in describe("0 8 * * *")


def test_format_times():
    fields = parse_cron("0,30 9 * * *")
    assert format_times(fields) == "09:00, 09:30"
