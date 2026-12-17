"""اختبارات luna_shopping_budget — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_shopping_budget import (
    budget_check,
    cart_summary,
    overspend_alert,
    prioritize_wishlist,
    split_budget,
)


def test_budget_check():
    result = budget_check(80, 100)
    assert result == {"within": True, "difference": 20.0}
    result = budget_check(120, 100)
    assert result == {"within": False, "difference": -20.0}
    try:
        budget_check(-1, 100)
        assert False
    except ValueError:
        pass


def test_prioritize():
    chosen, spent = prioritize_wishlist([("a", 40), ("b", 70), ("c", 30)], 100)
    assert chosen == ["a", "c"]
    assert spent == 70.0


def test_split():
    shares = split_budget(100, [1, 1, 2])
    assert shares == [25.0, 25.0, 50.0]
    try:
        split_budget(100, [])
        assert False
    except ValueError:
        pass


def test_alert():
    assert overspend_alert(110, 100, tolerance_pct=5) is True
    assert overspend_alert(104, 100, tolerance_pct=5) is False
    assert overspend_alert(90, 100) is False


def test_cart():
    summary = cart_summary([("x", 10), ("y", 30)])
    assert summary == {"items": 2, "total": 40.0, "average": 20.0}
    assert cart_summary([]) == {"items": 0, "total": 0.0, "average": 0.0}
    try:
        cart_summary([("x", -1)])
        assert False
    except ValueError:
        pass

