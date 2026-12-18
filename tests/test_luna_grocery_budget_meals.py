"""اختبارات luna_grocery_budget_meals — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_grocery_budget_meals import (
    budget_left,
    cheapest_meal,
    meals_under,
    plan_cost,
    week_plan,
)


def test_meals_under():
    out = meals_under(10)
    assert out == ["beans_rice", "eggs_bread", "lentil_soup"]
    assert meals_under(0) == []
    try:
        meals_under(-1)
        assert False
    except ValueError:
        pass


def test_week_plan():
    plan = week_plan(80)
    assert len(plan) == 7
    assert all(name == "beans_rice" for name in plan)
    short = week_plan(20)
    assert len(short) == 2
    assert week_plan(0) == []


def test_plan_cost():
    assert plan_cost(["beans_rice", "eggs_bread"]) == 17.0
    assert plan_cost([]) == 0.0


def test_cheapest_meal():
    assert cheapest_meal() == "beans_rice"


def test_budget_left():
    assert budget_left(["beans_rice"], 20) == 12.0
    assert budget_left([], 50) == 50.0
    try:
        budget_left([], -1)
        assert False
    except ValueError:
        pass
