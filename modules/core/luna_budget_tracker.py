"""luna_budget_tracker — متتبع الميزانية.

تتبع المصروفات مقابل الفئات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def add_expense(expenses, category, amount):
        "إضافة مصروف."
        if not isinstance(expenses, dict):
                raise ValueError("expenses must be dict")
        amount = float(amount)
        if amount < 0:
                raise ValueError("negative amount")
        if not category:
                raise ValueError("category required")
        expenses[category] = expenses.get(category, 0.0) + amount
        return expenses[category]


def total_spent(expenses):
        "إجمالي المصروفات."
        if not isinstance(expenses, dict):
                raise ValueError("expenses must be dict")
        return round(sum(expenses.values()), 2)


def over_categories(expenses, limits):
        "الفئات المتجاوزة للحدود."
        if not isinstance(limits, dict):
                raise ValueError("limits must be dict")
        over = []
        for category, limit in limits.items():
                if expenses.get(category, 0.0) > float(limit):
                        over.append(category)
        return sorted(over)


def remaining(expenses, budget):
        "المتبقي من الميزانية."
        budget = float(budget)
        if budget < 0:
                raise ValueError("negative budget")
        return round(budget - total_spent(expenses), 2)


def biggest_category(expenses):
        "أكبر فئة إنفاق."
        if not isinstance(expenses, dict) or not expenses:
                raise ValueError("expenses must be non-empty dict")
        return max(expenses.items(), key=lambda pair: pair[1])[0]


__all__ = [
    "add_expense", "total_spent", "over_categories",
    "remaining", "biggest_category",
]
