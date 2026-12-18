"""اختبارات luna_calorie_target — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_calorie_target import (
    bmr_female,
    bmr_male,
    goal_calories,
    plan_summary,
    tdee,
)


def test_bmr_male():
    assert bmr_male(70, 175, 30) == 1648.8
    try:
        bmr_male(0, 175, 30)
        assert False
    except ValueError:
        pass


def test_bmr_female():
    assert bmr_female(60, 165, 25) == 1320.3


def test_tdee():
    assert tdee(1500, "sedentary") == 1800.0
    assert tdee(1500, "active") == 2587.5
    try:
        tdee(1500, "extreme")
        assert False
    except KeyError:
        pass


def test_goal_calories():
    assert goal_calories(2000, "lose") == 1500.0
    assert goal_calories(2000, "maintain") == 2000.0
    assert goal_calories(2000, "gain") == 2300.0
    try:
        goal_calories(2000, "bulk")
        assert False
    except ValueError:
        pass


def test_plan_summary():
    summary = plan_summary(70, 175, 30, "male", "moderate", "maintain")
    assert summary["bmr"] == 1648.8
    assert summary["tdee"] == 2555.6
    assert summary["target"] == 2555.6
    try:
        plan_summary(70, 175, 30, "other", "moderate", "maintain")
        assert False
    except ValueError:
        pass
