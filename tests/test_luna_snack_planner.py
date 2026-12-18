"""اختبارات luna_snack_planner — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_snack_planner import (
    combo_calories,
    daily_snack_budget,
    options_under,
    snack_calories,
    within_budget,
)


def test_snack_calories():
    assert snack_calories("apple") == 95
    assert snack_calories("carrots") == 50
    try:
        snack_calories("chips")
        assert False
    except KeyError:
        pass


def test_within_budget():
    assert within_budget("apple", 100) is True
    assert within_budget("almonds", 100) is False
    try:
        within_budget("apple", -1)
        assert False
    except ValueError:
        pass


def test_options_under():
    assert options_under(100) == ["apple", "boiled_egg", "carrots"]
    assert options_under(0) == []
    try:
        options_under(-5)
        assert False
    except ValueError:
        pass


def test_combo_calories():
    assert combo_calories(["apple", "carrots"]) == 145
    assert combo_calories([]) == 0
    try:
        combo_calories(["chips"])
        assert False
    except KeyError:
        pass


def test_daily_snack_budget():
    assert daily_snack_budget(2000) == 400.0
    assert daily_snack_budget(2000, 0.9) == 200.0
    try:
        daily_snack_budget(2000, 1.5)
        assert False
    except ValueError:
        pass
