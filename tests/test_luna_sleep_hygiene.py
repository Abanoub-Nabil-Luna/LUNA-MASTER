"""اختبارات luna_sleep_hygiene — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_sleep_hygiene import (
    bedtime_for,
    cycles_in,
    hours_ok,
    sleep_quality_score,
    wake_summary,
)


def test_hours_ok():
    assert hours_ok(8) is True
    assert hours_ok(7) is True
    assert hours_ok(6) is False
    assert hours_ok(10) is False
    try:
        hours_ok(-1)
        assert False
    except ValueError:
        pass


def test_cycles_in():
    assert cycles_in(7.5) == 5.0
    assert cycles_in(3) == 2.0
    try:
        cycles_in(0)
        assert False
    except ValueError:
        pass


def test_bedtime_for():
    assert bedtime_for(6.5, 8) == 22.5
    assert bedtime_for(6, 8) == 22.0
    assert bedtime_for(5, 8) == 21.0
    try:
        bedtime_for(24, 8)
        assert False
    except ValueError:
        pass


def test_sleep_quality_score():
    assert sleep_quality_score(8, 0) == 100.0
    assert sleep_quality_score(8, 2) == 90.0
    assert sleep_quality_score(4, 0) == 50.0
    assert sleep_quality_score(0, 0) == 0.0


def test_wake_summary():
    summary = wake_summary(6, 7.5)
    assert summary["bedtime"] == 22.5
    assert summary["cycles"] == 5.0
    assert summary["quality"] == 100.0
