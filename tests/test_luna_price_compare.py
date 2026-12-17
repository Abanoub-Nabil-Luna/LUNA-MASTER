"""اختبارات luna_price_compare — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_price_compare import (
    best_offer,
    bulk_threshold,
    price_history_trend,
    savings_between,
    unit_price,
)


def test_unit_price():
    assert unit_price(10, 2) == 5.0
    try:
        unit_price(10, 0)
        assert False
    except ValueError:
        pass
    try:
        unit_price(-1, 2)
        assert False
    except ValueError:
        pass


def test_best_offer():
    offers = [("small", 10, 2), ("big", 30, 10), ("mid", 8, 1)]
    assert best_offer(offers) == ("big", 30, 10)
    assert best_offer([]) is None


def test_savings():
    value = savings_between(("big", 30, 10), ("mid", 8, 1))
    assert value == 62.5


def test_bulk():
    better, diff = bulk_threshold(5, 40, 10)
    assert better is True
    assert diff == 10.0
    better, diff = bulk_threshold(3, 40, 10)
    assert better is False


def test_trend():
    assert price_history_trend([1, 2, 3]) == "rising"
    assert price_history_trend([3, 2, 1]) == "falling"
    assert price_history_trend([1, 3, 2]) == "mixed"
    assert price_history_trend([5]) == "flat"

