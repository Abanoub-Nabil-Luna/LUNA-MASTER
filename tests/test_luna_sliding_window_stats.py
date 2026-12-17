"""اختبارات luna_sliding_window_stats — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_sliding_window_stats import (
    distinct_count_window,
    variance_window,
    window_averages,
    window_max_deque,
    window_sums,
)


def test_sums():
    assert window_sums([1, 2, 3, 4], 2) == [3, 5, 7]
    assert window_sums([5], 1) == [5]
    assert window_sums([], 2) == []
    assert window_sums([1, 2], 5) == []


def test_averages():
    assert window_averages([2, 4, 6], 2) == [3.0, 5.0]


def test_max():
    assert window_max_deque([1, 3, -1, -3, 5], 3) == [3, 3, 5]
    assert window_max_deque([4], 1) == [4]


def test_variance():
    values = [1, 2, 3]
    variances = variance_window(values, 3)
    assert variances == [1.0]
    single = variance_window([5], 1)
    assert single == [0.0]


def test_distinct():
    assert distinct_count_window([1, 1, 2, 3], 2) == [1, 2, 2]
    try:
        distinct_count_window([1], 0)
        assert False
    except ValueError:
        pass
