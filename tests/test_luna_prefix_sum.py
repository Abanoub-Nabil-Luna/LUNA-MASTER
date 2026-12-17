"""اختبارات luna_prefix_sum — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_prefix_sum import (
    apply_difference,
    build_query_table,
    count_smaller_than,
    difference_array,
    exclusive_prefix,
    pivot_balance,
    prefix_sums,
    query_table,
    range_sum,
    range_update,
)


def test_prefix_sums():
    assert prefix_sums([1, 2, 3]) == [1, 3, 6]
    assert prefix_sums([]) == []


def test_exclusive_prefix():
    assert exclusive_prefix([1, 2, 3]) == [0, 1, 3]
    assert exclusive_prefix([1, 2], initial=10) == [10, 11]


def test_range_sum():
    assert range_sum([1, 2, 3, 4], 1, 2) == 5
    assert range_sum([5], 0, 0) == 5


def test_range_sum_bad():
    try:
        range_sum([1, 2], 2, 5)
        assert False, "expected IndexError"
    except IndexError:
        pass


def test_query_table():
    table = build_query_table([2, 4, 6])
    assert query_table(table, 0, 2) == 12
    assert query_table(table, 1, 1) == 4


def test_difference_array():
    diff = difference_array(5, [(1, 3, 2)])
    assert diff == [0, 2, 0, 0, -2]
    assert apply_difference(diff) == [0, 2, 2, 2, 0]


def test_difference_bad():
    try:
        difference_array(3, [(0, 5, 1)])
        assert False, "expected IndexError"
    except IndexError:
        pass


def test_range_update():
    assert range_update([0, 0, 0, 0], 1, 2, 5) == [0, 5, 5, 0]


def test_count_smaller_than():
    assert count_smaller_than([5, 1, 9, 3], 4) == 2


def test_pivot_balance():
    assert pivot_balance([1, 7, 3, 6, 5, 6]) == 3
    assert pivot_balance([1, 2, 3]) == -1
    assert pivot_balance([2, 1, -1]) == 0
