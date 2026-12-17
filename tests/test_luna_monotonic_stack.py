"""اختبارات luna_monotonic_stack — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_monotonic_stack import (
        largest_rectangle_histogram,
        next_greater,
        next_smaller,
        previous_greater,
        stock_span_impl,
        trapping_rain_water,
)


def test_next_greater():
        assert next_greater([4, 5, 2, 25]) == [5, 25, 25, -1]
        assert next_greater([5, 4, 3]) == [-1, -1, -1]
        assert next_greater([]) == []


def test_next_greater_cyclic():
        assert next_greater([1, 2, 1], cyclic=True) == [2, -1, 2]


def test_next_smaller():
        assert next_smaller([4, 8, 5, 2]) == [2, 5, 2, -1]


def test_previous_greater():
        assert previous_greater([1, 5, 3]) == [-1, -1, 5]


def test_stock_span():
        assert stock_span_impl([100, 80, 60, 70, 60, 75, 85]) == [1, 1, 1, 2, 1, 4, 6]


def test_largest_rectangle():
        assert largest_rectangle_histogram([2, 1, 5, 6, 2, 3]) == 10
        assert largest_rectangle_histogram([]) == 0
        assert largest_rectangle_histogram([5]) == 5


def test_trapping_rain():
        assert trapping_rain_water([0, 1, 0, 2, 1, 0, 1, 3, 2, 1, 2, 1]) == 6
        assert trapping_rain_water([4, 2, 3]) == 1
        assert trapping_rain_water([1, 2]) == 0
        assert trapping_rain_water([]) == 0
