"""اختبارات luna_budget_meals — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_budget_meals import (
    affordable,
    cheapest_meal,
    plan_for_budget,
    savings_vs,
    week_cost,
)


def test_cheapest_meal():
    assert cheapest_meal() == "lentils"


def test_affordable():
    assert affordable(10) == ["beans_pasta", "lentils"]
    assert affordable(7) == []
    assert affordable(25) == sorted(MEAL_COSTS)
    try:
        affordable(-1)
        assert False
    except ValueError:
        pass


def test_week_cost():
    assert week_cost(["lentils", "eggs_rice"]) == 20.0
    try:
        week_cost(["lentils", "sushi"])
        assert False
    except KeyError:
        pass
    try:
        week_cost([])
        assert False
    except ValueError:
        pass


def test_savings_vs():
    assert savings_vs(20, "lentils") == 12.0
    assert savings_vs(5, "lentils") == -3.0
    try:
        savings_vs(10, "sushi")
        assert False
    except KeyError:
        pass


def test_plan_for_budget():
    assert plan_for_budget(24) == 3
    assert plan_for_budget(7) == 0
    try:
        plan_for_budget(-5)
        assert False
    except ValueError:
        pass
