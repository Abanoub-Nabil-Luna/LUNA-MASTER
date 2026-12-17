"""اختبارات luna_meal_tracker — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_meal_tracker import (
    MealLog,
    macro_split,
    protein_grams_target,
)


def test_meal_log():
    log = MealLog(calorie_goal=2000)
    log.add_meal("breakfast", 500)
    log.add_meal("lunch", 800)
    assert log.total_calories() == 1300
    assert log.remaining() == 700
    assert log.over_budget() is False
    log.add_meal("dinner", 800)
    assert log.over_budget() is True
    assert log.biggest_meal() == ("lunch", 800)


def test_meal_errors():
    try:
        MealLog(calorie_goal=0)
        assert False
    except ValueError:
        pass
    log = MealLog()
    try:
        log.add_meal("x", -5)
        assert False
    except ValueError:
        pass
    assert log.biggest_meal() is None


def test_macro_split():
    split = macro_split(2000, 30, 40, 30)
    assert split == {"protein": 600.0, "carbs": 800.0, "fat": 600.0}
    try:
        macro_split(2000, 50, 50, 50)
        assert False
    except ValueError:
        pass
    try:
        macro_split(2000, -10, 60, 50)
        assert False
    except ValueError:
        pass


def test_protein_target():
    assert protein_grams_target(70) == 112.0
    assert protein_grams_target(80, 2.0) == 160.0
    try:
        protein_grams_target(0)
        assert False
    except ValueError:
        pass
