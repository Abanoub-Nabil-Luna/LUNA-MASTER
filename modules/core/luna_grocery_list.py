"""luna_grocery_list — قائمة البقالة.

بناء قائمة شراء وتقدير تكلفتها. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def build_list(needed, owned):
        "بناء قائمة الشراء."
        if not isinstance(needed, dict) or not isinstance(owned, dict):
                raise ValueError("needed and owned must be dict")
        shopping = {}
        for item, amount in needed.items():
                have = float(owned.get(item, 0))
                short = round(float(amount) - have, 3)
                if short > 0:
                        shopping[item] = short
        return shopping


def estimate_cost(shopping, prices):
        "تقدير التكلفة."
        if not isinstance(shopping, dict) or not isinstance(prices, dict):
                raise ValueError("shopping and prices must be dict")
        total = 0.0
        for item, amount in shopping.items():
                if item not in prices:
                        raise KeyError("no price for: " + str(item))
                total += float(amount) * float(prices[item])
        return round(total, 2)


def within_budget(cost, budget):
        "هل التكلفة ضمن الميزانية؟"
        cost = float(cost)
        budget = float(budget)
        if budget < 0 or cost < 0:
                raise ValueError("negative values")
        return cost <= budget


def trim_to_budget(shopping, prices, budget):
        "قص القائمة حسب الميزانية."
        if not isinstance(shopping, dict) or not isinstance(prices, dict):
                raise ValueError("shopping and prices must be dict")
        budget = float(budget)
        if budget < 0:
                raise ValueError("negative budget")
        kept = {}
        spent = 0.0
        for item in sorted(shopping, key=lambda i: (-float(prices.get(i, 0)), i)):
                price = float(prices.get(item, 0))
                line = float(shopping[item]) * price
                if spent + line <= budget:
                        kept[item] = shopping[item]
                        spent += line
        return kept


def list_summary(shopping, prices):
        "ملخص القائمة."
        cost = estimate_cost(shopping, prices)
        return {"items": len(shopping), "cost": cost}


__all__ = [
    "build_list", "estimate_cost", "within_budget",
    "trim_to_budget", "list_summary",
]
