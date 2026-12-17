"""اختبارات luna_stock_span — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_stock_span import (
    daily_change,
    max_profit_many,
    max_profit_one,
    stock_span,
)


def test_span():
    assert stock_span([100, 80, 60, 70, 60, 75, 85]) == [1, 1, 1, 2, 1, 4, 6]
    assert stock_span([10, 10, 10]) == [1, 2, 3]
    assert stock_span([]) == []
    assert stock_span([5]) == [1]


def test_profit_one():
    assert max_profit_one([7, 1, 5, 3, 6, 4]) == 5
    assert max_profit_one([7, 6, 4, 3, 1]) == 0
    assert max_profit_one([]) == 0


def test_profit_many():
    assert max_profit_many([1, 2, 3, 4, 5]) == 4
    assert max_profit_many([7, 6, 4, 3, 1]) == 0
    assert max_profit_many([1, 5, 3, 6]) == 7


def test_daily_change():
    assert daily_change([1, 3, 2]) == [2, -1]
    assert daily_change([5]) == []
    assert daily_change([]) == []

