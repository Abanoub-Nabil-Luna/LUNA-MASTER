"""اختبارات luna_kadane — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_kadane import (
        max_circular_sum,
        max_product_subarray,
        max_subarray_bounds,
        max_subarray_sum,
        min_subarray_sum,
)


def test_max_subarray():
        assert max_subarray_sum([-2, 1, -3, 4, -1, 2, 1, -5, 4]) == 6
        assert max_subarray_sum([5]) == 5
        assert max_subarray_sum([-3]) == -3


def test_max_subarray_empty():
        try:
                max_subarray_sum([])
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_max_subarray_bounds():
        total, bounds = max_subarray_bounds([-2, 1, -3, 4, -1, 2, 1, -5, 4])
        assert total == 6
        assert bounds == (3, 6)


def test_min_subarray():
        assert min_subarray_sum([2, -5, 3, -1]) == -5
        assert min_subarray_sum([4]) == 4


def test_max_circular():
        assert max_circular_sum([5, -2, 3, 4]) == 12
        assert max_circular_sum([-1, -2, -3]) == -1
        assert max_circular_sum([8]) == 8


def test_max_product():
        assert max_product_subarray([2, 3, -2, 4]) == 6
        assert max_product_subarray([-2, 0, -1]) == 0
        assert max_product_subarray([-2, 3, -4]) == 24
