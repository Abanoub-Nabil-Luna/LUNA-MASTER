"""اختبارات luna_expense_split — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_expense_split import (
    balances,
    equal_split,
    per_person_shares,
    settlement,
)


def test_equal_split():
    assert equal_split(100, 4) == 25.0
    assert equal_split(10, 3) == 3.33
    try:
        equal_split(100, 0)
        assert False
    except ValueError:
        pass


def test_per_person_shares():
    shares = per_person_shares(90, {"a": 1, "b": 2})
    assert shares == {"a": 30.0, "b": 60.0}
    try:
        per_person_shares(90, {})
        assert False
    except ValueError:
        pass


def test_balances():
    shares = {"a": 30.0, "b": 60.0}
    paid = {"a": 90.0, "b": 0.0}
    result = balances(shares, paid)
    assert result == {"a": 60.0, "b": -60.0}
    try:
        balances(shares, {"a": 90.0})
        assert False
    except ValueError:
        pass


def test_settlement():
    transfers = settlement({"a": 60.0, "b": -60.0})
    assert len(transfers) == 1
    assert transfers[0]["from"] == "b"
    assert transfers[0]["to"] == "a"
    assert transfers[0]["amount"] == 60.0
    assert settlement({}) == []
