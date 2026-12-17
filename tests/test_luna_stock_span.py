"""اختبارات luna_stock_span — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_stock_span import (
        StockSpanner,
        days_to_recover,
        drawdown_max,
        max_profit_many_transactions,
        max_profit_one_transaction,
        max_profit_two_transactions,
)


def test_spanner():
    spanner = StockSpanner()
    assert spanner.next(100) == 1
    assert spanner.next(80) == 1
    assert spanner.next(60) == 1
    assert spanner.next(70) == 2
    assert spanner.next(75) == 4
    assert spanner.next(85) == 6


def test_profit_one():
    assert max_profit_one_transaction([7, 1, 5, 3, 6, 4]) == 5
    assert max_profit_one_transaction([7, 6, 4, 3, 1]) == 0
    assert max_profit_one_transaction([5]) == 0


def test_profit_many():
    assert max_profit_many_transactions([1, 2, 3, 4, 5]) == 4
    assert max_profit_many_transactions([7, 6, 4, 3, 1]) == 0


def test_profit_two():
    assert max_profit_two_transactions([3, 3, 5, 0, 0, 3, 1, 4]) == 6
    assert max_profit_two_transactions([1, 2, 3, 4, 5]) == 4


def test_drawdown():
    assert drawdown_max([10, 12, 8, 15]) == -4
    assert drawdown_max([1, 2, 3]) == 0


def test_days_to_recover():
    assert days_to_recover([5, 4, 3, 6], 0) == 3
    assert days_to_recover([5, 4, 3], 0) is None


def test_days_bad_index():
    try:
        days_to_recover([1], 9)
        assert False, "expected IndexError"
    except IndexError:
        pass
