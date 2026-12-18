"""اختبارات luna_magnesium_foods — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_magnesium_foods import (
    daily_total,
    magnesium_mg,
    rda_check,
    serving_to_rda,
    top_foods,
)


def test_magnesium_mg():
    assert magnesium_mg("spinach", 100) == 79.0
    assert magnesium_mg("avocado", 200) == 58.0
    assert magnesium_mg("spinach", 0) == 0.0
    try:
        magnesium_mg("chips", 100)
        assert False
    except KeyError:
        pass


def test_daily_total():
    foods = {"spinach": 100, "cashews": 50}
    assert daily_total(foods) == 225.0
    try:
        daily_total({})
        assert False
    except ValueError:
        pass


def test_rda_check():
    result = rda_check(400, "male")
    assert result["met"] is True
    assert result["pct"] == 100.0
    result = rda_check(200, "female")
    assert result["met"] is False
    try:
        rda_check(100, "other")
        assert False
    except ValueError:
        pass


def test_top_foods():
    assert top_foods(1) == ["cashews"]
    assert len(top_foods()) == 3
    try:
        top_foods(0)
        assert False
    except ValueError:
        pass


def test_serving_to_rda():
    assert serving_to_rda("cashews", "male") == 2
    assert serving_to_rda("avocado", "female") == 11
    try:
        serving_to_rda("chips", "male")
        assert False
    except KeyError:
        pass
