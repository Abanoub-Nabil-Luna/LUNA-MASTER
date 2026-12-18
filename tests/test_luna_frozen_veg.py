"""اختبارات luna_frozen_veg — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_frozen_veg import (
    boil_minutes,
    cooking_plan,
    freezer_life_months,
    no_thaw_needed,
    vitamin_tip,
)


def test_freezer_life_months():
    assert freezer_life_months("peas") == 8
    assert freezer_life_months("mixed") == 10
    try:
        freezer_life_months("mango")
        assert False
    except KeyError:
        pass


def test_boil_minutes():
    assert boil_minutes("peas") == 3
    assert boil_minutes("broccoli") == 4
    try:
        boil_minutes("carrot_cake")
        assert False
    except KeyError:
        pass


def test_no_thaw_needed():
    assert no_thaw_needed("peas") is True
    assert no_thaw_needed("fresh_bread") is False


def test_cooking_plan():
    plan = cooking_plan("peas", 1)
    assert plan == {"veg": "peas", "minutes": 3, "servings": 1}
    assert cooking_plan("mixed", 4)["minutes"] == 6
    try:
        cooking_plan("peas", 0)
        assert False
    except ValueError:
        pass
    try:
        cooking_plan("corn_dog", 2)
        assert False
    except KeyError:
        pass


def test_vitamin_tip():
    assert vitamin_tip("spinach") == "steam_better"
    assert vitamin_tip("broccoli") == "quick_boil"
