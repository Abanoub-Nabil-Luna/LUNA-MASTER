"""اختبارات luna_food_portions — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_food_portions import (
    STANDARD_PORTIONS,
    compare_portions,
    daily_servings_plan,
    portion_grams,
    portions_equivalent,
    portions_to_grams,
)


def test_portion_grams():
    assert portion_grams("rice_cooked") == 180
    assert portion_grams("nuts") == 28
    assert "milk" in STANDARD_PORTIONS
    try:
        portion_grams("pizza")
        assert False
    except KeyError:
        pass


def test_portions_equivalent():
    assert portions_equivalent("milk", 480) == 2.0
    assert portions_equivalent("milk", 120) == 0.5
    assert portions_equivalent("rice_cooked", 0) == 0.0
    try:
        portions_equivalent("milk", -10)
        assert False
    except ValueError:
        pass


def test_portions_to_grams():
    assert portions_to_grams("meat", 2) == 240.0
    assert portions_to_grams("cheese", 0.5) == 15.0
    try:
        portions_to_grams("meat", -1)
        assert False
    except ValueError:
        pass


def test_compare_portions():
    assert compare_portions("milk", "cheese") == 8.0
    assert compare_portions("nuts", "oil") == 2.0


def test_daily_servings_plan():
    plan = {"milk": 1, "cheese": 2, "fruit": 1}
    total = daily_servings_plan(plan)
    assert total == 420.0
    assert daily_servings_plan({}) == 0.0
