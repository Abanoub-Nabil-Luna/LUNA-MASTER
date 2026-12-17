"""اختبارات luna_counting_sort — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_counting_sort import (
        counting_sort,
        counting_sort_stable,
        digit_sort,
        frequency_table,
)


def test_counting_sort_basic():
        assert counting_sort([4, 2, 2, 0]) == [0, 2, 2, 4]
        assert counting_sort([]) == []
        assert counting_sort([5]) == [5]


def test_counting_sort_negative():
        try:
                counting_sort([1, -2])
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_counting_sort_exceeds():
        try:
                counting_sort([10], max_value=5)
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_counting_sort_stable():
        items = [("b", 1), ("a", 1), ("c", 0)]
        out = counting_sort_stable(items, key=lambda p: p[1], max_value=2)
        assert out == [("c", 0), ("b", 1), ("a", 1)]


def test_digit_sort():
        assert digit_sort([12, 3, 21]) == [21, 12, 3]


def test_frequency_table():
        table = frequency_table([1, 1, 2], max_value=3)
        assert table == {0: 0, 1: 2, 2: 1, 3: 0}


def test_frequency_empty():
        assert frequency_table([]) == {}
