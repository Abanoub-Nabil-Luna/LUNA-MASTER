"""اختبارات luna_budget_tracker — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_budget_tracker import (
    add_expense,
    biggest_category,
    over_categories,
    remaining,
    total_spent,
)


def test_add_expense():
    expenses = {}
    assert add_expense(expenses, "food", 50) == 50.0
    assert add_expense(expenses, "food", 25.5) == 75.5
    try:
        add_expense(expenses, "food", -1)
        assert False
    except ValueError:
        pass
    try:
        add_expense(expenses, "", 10)
        assert False
    except ValueError:
        pass


def test_total_spent():
    expenses = {"food": 100.0, "transport": 50.5}
    assert total_spent(expenses) == 150.5
    assert total_spent({}) == 0.0


def test_over_categories():
    expenses = {"food": 600, "fun": 100}
    limits = {"food": 500, "fun": 150}
    assert over_categories(expenses, limits) == ["food"]
    assert over_categories({}, limits) == []


def test_remaining():
    expenses = {"food": 300}
    assert remaining(expenses, 500) == 200.0
    assert remaining({}, 500) == 500.0
    try:
        remaining(expenses, -1)
        assert False
    except ValueError:
        pass


def test_biggest_category():
    expenses = {"food": 300, "rent": 1200}
    assert biggest_category(expenses) == "rent"
    try:
        biggest_category({})
        assert False
    except ValueError:
        pass
