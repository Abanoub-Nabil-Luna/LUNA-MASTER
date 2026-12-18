"""اختبارات luna_smoothie_builder — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_smoothie_builder import (
    base_calories,
    fruit_calories,
    recipe_score,
    smoothie_calories,
    validate_recipe,
)


def test_base_calories():
    assert base_calories("milk") == 120
    assert base_calories("water") == 0
    try:
        base_calories("juice")
        assert False
    except KeyError:
        pass


def test_fruit_calories():
    assert fruit_calories("banana") == 105
    assert fruit_calories("berries") == 60
    try:
        fruit_calories("pineapple")
        assert False
    except KeyError:
        pass


def test_smoothie_calories():
    assert smoothie_calories("milk", ["banana"]) == 225
    assert smoothie_calories("water", ["berries", "apple"]) == 140
    try:
        smoothie_calories("milk", "banana")
        assert False
    except ValueError:
        pass


def test_validate_recipe():
    assert validate_recipe("milk", ["banana"]) is True
    try:
        validate_recipe("milk", [])
        assert False
    except ValueError:
        pass


def test_recipe_score():
    assert recipe_score("water", ["berries"]) == "light"
    assert recipe_score("milk", ["banana"]) == "balanced"
    assert recipe_score("yogurt", ["banana", "mango"]) == "heavy"
