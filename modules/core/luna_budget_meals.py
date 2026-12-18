"""luna_budget_meals — وجبات الميزانية.

تخطيط وجبات اقتصادية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

MEAL_COSTS = {
    "lentils": 8.0,
    "eggs_rice": 12.0,
    "beans_pasta": 10.0,
    "chicken_potato": 22.0,
}


def cheapest_meal():
        "أرخص وجبة."
        return min(MEAL_COSTS.items(), key=lambda pair: pair[1])[0]


def affordable(cash):
        "الوجبات الممكنة بالميزانية."
        cash = float(cash)
        if cash < 0:
                raise ValueError("negative cash")
        return sorted(m for m, c in MEAL_COSTS.items() if c <= cash)


def week_cost(day_meals):
        "تكلفة الأسبوع."
        if not isinstance(day_meals, list) or not day_meals:
                raise ValueError("day_meals must be non-empty list")
        total = 0.0
        for meal in day_meals:
                if meal not in MEAL_COSTS:
                        raise KeyError("unknown meal: " + str(meal))
                total += MEAL_COSTS[meal]
        return round(total, 2)


def savings_vs(cash, target_meal):
        "المتبقي بعد الوجبة المستهدفة."
        if target_meal not in MEAL_COSTS:
                raise KeyError("unknown meal")
        cash = float(cash)
        if cash < 0:
                raise ValueError("negative cash")
        return round(cash - MEAL_COSTS[target_meal], 2)


def plan_for_budget(cash):
        "خطة وجبات بميزانية (عدد وجبات أرخص وجبة)."
        cash = float(cash)
        if cash < 0:
                raise ValueError("negative cash")
        minimum = min(MEAL_COSTS.values())
        return int(cash // minimum)


__all__ = [
    "MEAL_COSTS", "cheapest_meal", "affordable",
    "week_cost", "savings_vs", "plan_for_budget",
]
