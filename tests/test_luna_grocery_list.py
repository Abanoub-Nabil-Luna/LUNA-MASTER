"""اختبارات luna_grocery_list — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_grocery_list import (
    build_list,
    estimate_cost,
    list_summary,
    trim_to_budget,
    within_budget,
)


def test_build_list():
    needed = {"rice": 2.0, "oil": 1.0}
    owned = {"rice": 1.0}
    assert build_list(needed, owned) == {"rice": 1.0, "oil": 1.0}
    assert build_list({}, {}) == {}
    try:
        build_list("x", {})
        assert False
    except ValueError:
        pass


def test_estimate_cost():
    shopping = {"rice": 2.0, "oil": 1.0}
    prices = {"rice": 10.0, "oil": 20.0}
    assert estimate_cost(shopping, prices) == 40.0
    try:
        estimate_cost(shopping, {"rice": 10.0})
        assert False
    except KeyError:
        pass


def test_within_budget():
    assert within_budget(40, 50) is True
    assert within_budget(50, 50) is True
    assert within_budget(60, 50) is False


def test_trim_to_budget():
    shopping = {"oil": 1.0, "rice": 2.0}
    prices = {"oil": 20.0, "rice": 10.0}
    kept = trim_to_budget(shopping, prices, 30.0)
    assert kept == {"rice": 2.0}
    assert trim_to_budget(shopping, prices, 100.0) == shopping


def test_list_summary():
    shopping = {"rice": 2.0}
    prices = {"rice": 10.0}
    summary = list_summary(shopping, prices)
    assert summary == {"items": 1, "cost": 20.0}
