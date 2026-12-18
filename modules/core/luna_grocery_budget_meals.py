"""luna_grocery_budget_meals — وجبات بميزانية.

اختيار وجبات حسب التكلفة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

MEAL_COST = {
    "beans_rice": 8.0,
    "lentil_soup": 10.0,
    "pasta_tomato": 12.0,
    "chicken_rice": 22.0,
    "beef_stew": 35.0,
    "eggs_bread": 9.0,
}


def meals_under(budget_per_meal):
        "وجبات تحت سقف تكلفة."
        budget_per_meal = float(budget_per_meal)
        if budget_per_meal < 0:
                raise ValueError("negative budget")
        return sorted(
            name for name, cost in MEAL_COST.items() if cost <= budget_per_meal
        )


def week_plan(budget_total):
        "خطة أسبوع بأقل تكلفة ممكنة (7 وجبات)."
        budget_total = float(budget_total)
        if budget_total < 0:
                raise ValueError("negative budget")
        cheapest = sorted(MEAL_COST.items(), key=lambda pair: (pair[1], pair[0]))
        plan = []
        spent = 0.0
        for name, cost in cheapest:
                while spent + cost <= budget_total and len(plan) < 7:
                        plan.append(name)
                        spent = round(spent + cost, 2)
        return plan


def plan_cost(plan):
        "تكلفة الخطة."
        return round(sum(MEAL_COST[name] for name in plan), 2)


def cheapest_meal():
        "أرخص وجبة في الفهرس."
        return min(MEAL_COST.items(), key=lambda pair: (pair[1], pair[0]))[0]


def budget_left(plan, budget_total):
        "المتبقي من الميزانية."
        budget_total = float(budget_total)
        if budget_total < 0:
                raise ValueError("negative budget")
        return round(budget_total - plan_cost(plan), 2)


__all__ = [
    "MEAL_COST", "meals_under", "week_plan",
    "plan_cost", "cheapest_meal", "budget_left",
]
