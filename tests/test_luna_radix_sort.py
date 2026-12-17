"""اختبارات luna_radix_sort — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_radix_sort import (
        digit_count,
        most_significant_digit,
        radix_sort,
        radix_sort_keys,
)


def test_radix_sort_basic():
        assert radix_sort([170, 45, 75, 90, 2, 802]) == [2, 45, 75, 90, 170, 802]
        assert radix_sort([]) == []
        assert radix_sort([0, 0]) == [0, 0]


def test_radix_sort_negative():
        try:
                radix_sort([1, -3])
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_radix_sort_base2():
        assert radix_sort([4, 1, 3, 2], base=2) == [1, 2, 3, 4]


def test_radix_sort_keys():
        items = ["bb", "a", "ccc"]
        out = radix_sort_keys(items, key=lambda s: len(s))
        assert out == ["a", "bb", "ccc"]


def test_most_significant_digit():
        assert most_significant_digit(305) == 3
        assert most_significant_digit(9) == 9


def test_digit_count():
        assert digit_count(0) == 1
        assert digit_count(999) == 3
        assert digit_count(255, base=2) == 8
