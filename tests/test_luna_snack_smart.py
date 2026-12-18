"""اختبارات luna_snack_smart — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_snack_smart import (
    SNACKS,
    budget_left,
    combo_calories,
    snack_score,
    snacks_under,
    smart_pick,
)


def test_snacks_under():
    out = snacks_under(100)
    assert out == ["apple", "boiled_egg", "carrot_sticks"]
    assert snacks_under(0) == []
    try:
        snacks_under(-1)
        assert False
    except ValueError:
        pass


def test_budget_left():
    assert budget_left("apple", 300, 100) == 105.0
    assert budget_left("apple", 95, 0) == 0.0
    try:
        budget_left("chips", 300, 0)
        assert False
    except KeyError:
        pass


def test_snack_score():
    assert snack_score("apple") == 3
    assert snack_score("popcorn") == 2
    assert snack_score("almonds") == 2
    assert snack_score("dark_chocolate") == 1
    try:
        snack_score("chips")
        assert False
    except KeyError:
        pass


def test_combo_calories():
    assert combo_calories(["apple", "boiled_egg"]) == 165
    assert combo_calories([]) == 0
    assert SNACKS["carrot_sticks"] == 50


def test_smart_pick():
    assert smart_pick(100) == "carrot_sticks"
    assert smart_pick(150, "tastiest") == "granola_bar"
    assert smart_pick(10) is None
    try:
        smart_pick(100, "random")
        assert False
    except ValueError:
        pass
