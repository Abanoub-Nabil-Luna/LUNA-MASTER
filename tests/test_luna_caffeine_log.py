"""اختبارات luna_caffeine_log — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_caffeine_log import (
    caffeine_mg,
    daily_limit_ok,
    daily_total,
    remaining_after,
    safe_cutoff,
)


def test_caffeine_mg():
    assert caffeine_mg("coffee") == 95
    assert caffeine_mg("tea") == 45
    try:
        caffeine_mg("juice")
        assert False
    except KeyError:
        pass


def test_daily_total():
    assert daily_total(["coffee", "tea"]) == 140
    assert daily_total([]) == 0
    try:
        daily_total(["juice"])
        assert False
    except KeyError:
        pass


def test_daily_limit_ok():
    assert daily_limit_ok(400) is True
    assert daily_limit_ok(401) is False
    assert daily_limit_ok(300, 250) is False
    try:
        daily_limit_ok(-1)
        assert False
    except ValueError:
        pass


def test_remaining_after():
    assert remaining_after("coffee", 0) == 95.0
    assert remaining_after("coffee", 5) == 47.5
    assert remaining_after("coffee", 10) == 23.8
    try:
        remaining_after("coffee", -1)
        assert False
    except ValueError:
        pass


def test_safe_cutoff():
    assert safe_cutoff(23) == 17
    assert safe_cutoff(23, 8) == 15
    try:
        safe_cutoff(24)
        assert False
    except ValueError:
        pass
