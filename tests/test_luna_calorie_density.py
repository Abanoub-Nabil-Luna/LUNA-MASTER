"""اختبارات luna_calorie_density — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_calorie_density import (
    classify,
    density,
    rank_foods,
    swap_savings,
    volume_for_calories,
)


def test_density():
    assert density(200, 100) == 2.0
    assert density(90, 100) == 0.9
    try:
        density(100, 0)
        assert False
    except ValueError:
        pass
    try:
        density(-5, 100)
        assert False
    except ValueError:
        pass


def test_classify():
    assert classify(0.9) == "low"
    assert classify(2.5) == "medium"
    assert classify(4.0) == "medium"
    assert classify(7.7) == "high"
    try:
        classify(-1)
        assert False
    except ValueError:
        pass


def test_rank_foods():
    foods = [("oil", 900, 100), ("veg", 30, 100), ("rice", 350, 100)]
    ranked = rank_foods(foods)
    assert ranked[0][0] == "veg" and ranked[-1][0] == "oil"
    assert rank_foods([]) == []


def test_volume_for_calories():
    assert volume_for_calories(200, 2.0) == 100.0
    assert volume_for_calories(0, 2.0) == 0.0
    try:
        volume_for_calories(100, 0)
        assert False
    except ValueError:
        pass


def test_swap_savings():
    saved = swap_savings(("chips", 550, 100), ("popcorn", 380, 100))
    assert saved == 170.0
    try:
        swap_savings(("a", 100, 50), ("b", 90, 60))
        assert False
    except ValueError:
        pass
