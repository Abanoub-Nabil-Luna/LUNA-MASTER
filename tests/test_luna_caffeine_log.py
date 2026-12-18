"""اختبارات luna_caffeine_log — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_caffeine_log import (
    day_total,
    drink_mg,
    remaining_allowance,
    safe_check,
    strongest,
)


def test_drink_mg():
    assert drink_mg("coffee") == 95
    assert drink_mg("tea", 2) == 94
    assert drink_mg("coffee", 0) == 0
    try:
        drink_mg("lemonade")
        assert False
    except KeyError:
        pass


def test_day_total():
    assert day_total([("coffee", 2), ("tea", 1)]) == 237
    assert day_total([]) == 0
    assert day_total([("cola", 1)]) == 34


def test_safe_check():
    assert safe_check(400) is True
    assert safe_check(401) is False
    assert safe_check(0) is True
    try:
        safe_check(-1)
        assert False
    except ValueError:
        pass


def test_remaining_allowance():
    assert remaining_allowance(300) == 100.0
    assert remaining_allowance(450) == 0.0
    assert remaining_allowance(0) == 400.0


def test_strongest():
    assert strongest([("tea", 1), ("coffee", 1)]) == "coffee"
    assert strongest([("cola", 2), ("tea", 1)]) == "tea"
    assert strongest([]) is None
