"""اختبارات luna_coffee_manners — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_coffee_manners import (
    caffeine_after_cups,
    cups_safe,
    last_safe_cup,
    morning_only,
    weekly_caffeine,
)


def test_cups_safe():
    assert cups_safe(4) is True
    assert cups_safe(5) is True
    assert cups_safe(6) is False
    try:
        cups_safe(-1)
        assert False
    except ValueError:
        pass


def test_caffeine_after_cups():
    assert caffeine_after_cups(2) == 190.0
    assert caffeine_after_cups(0) == 0.0
    assert caffeine_after_cups(4) == 380.0


def test_last_safe_cup():
    assert last_safe_cup(23) == 17
    assert last_safe_cup(23, 8) == 15
    assert last_safe_cup(6) == 0
    try:
        last_safe_cup(24)
        assert False
    except ValueError:
        pass


def test_morning_only():
    assert morning_only(2, 10) is True
    assert morning_only(2, 15) is False
    assert morning_only(6, 10) is False


def test_weekly_caffeine():
    assert weekly_caffeine([2, 2, 2, 2, 2]) == 950.0
    try:
        weekly_caffeine([])
        assert False
    except ValueError:
        pass
