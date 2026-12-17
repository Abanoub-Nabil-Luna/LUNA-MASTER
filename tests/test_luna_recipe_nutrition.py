"""اختبارات luna_recipe_nutrition — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_recipe_nutrition import (
    calories_density,
    lightest_ingredient,
    macros_from_grams,
    per_serving,
    recipe_calories,
)


def test_calories():
    total = recipe_calories([("rice", 100, 350), ("oil", 10, 900)])
    assert total == 440.0
    assert recipe_calories([]) == 0.0
    try:
        recipe_calories([("x", -1, 100)])
        assert False
    except ValueError:
        pass


def test_per_serving():
    assert per_serving(900, 3) == 300.0
    try:
        per_serving(900, 0)
        assert False
    except ValueError:
        pass


def test_macros():
    assert macros_from_grams(10, 20, 5) == 145.0
    assert macros_from_grams(0, 0, 0) == 0.0
    try:
        macros_from_grams(-1, 0, 0)
        assert False
    except ValueError:
        pass


def test_density():
    assert calories_density(200, 100) == 2.0
    try:
        calories_density(100, 0)
        assert False
    except ValueError:
        pass


def test_lightest():
    items = [("oil", 10, 900), ("rice", 100, 350), ("veg", 100, 30)]
    assert lightest_ingredient(items) == ("veg", 100, 30)
    assert lightest_ingredient([]) is None
