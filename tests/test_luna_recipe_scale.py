"""اختبارات luna_recipe_scale — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_recipe_scale import (
    ingredient_totals,
    scale_for_servings,
    scale_recipe,
    servings_factor,
    unit_conversion,
)


def test_scale():
    scaled = scale_recipe({"rice": 200, "salt": 5}, 2)
    assert scaled == {"rice": 400.0, "salt": 10.0}
    try:
        scale_recipe({"rice": 1}, 0)
        assert False
    except ValueError:
        pass


def test_factor():
    assert servings_factor(4, 8) == 2.0
    assert servings_factor(4, 2) == 0.5
    try:
        servings_factor(0, 4)
        assert False
    except ValueError:
        pass


def test_for_servings():
    scaled = scale_for_servings({"rice": 100}, 2, 6)
    assert scaled == {"rice": 300.0}


def test_units():
    assert unit_conversion(1, "kg", "g") == 1000.0
    assert unit_conversion(500, "g", "kg") == 0.5
    try:
        unit_conversion(1, "kg", "l")
        assert False
    except ValueError:
        pass
    try:
        unit_conversion(1, "stone", "g")
        assert False
    except ValueError:
        pass


def test_totals():
    totals = ingredient_totals(
        [
            {"rice": 100, "salt": 2},
            {"rice": 150},
        ]
    )
    assert totals == {"rice": 250.0, "salt": 2.0}

