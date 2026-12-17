"""اختبارات luna_max_product_subarray — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_max_product_subarray import (
    max_ones_product,
    max_product_pair,
    max_product_subarray,
    min_product_subarray,
    product_of_all,
)


def test_max_product():
    assert max_product_subarray([2, 3, -2, 4]) == 6
    assert max_product_subarray([-2, 0, -1]) == 0
    assert max_product_subarray([-2, 3, -4]) == 24
    assert max_product_subarray([5]) == 5
    assert max_product_subarray([]) == 0


def test_pair():
    assert max_product_pair([1, 5, -3, 4]) == 20
    assert max_product_pair([-1, -2]) == 2


def test_pair_bad():
    try:
        max_product_pair([1])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_min_product():
    assert min_product_subarray([-2, 3, -4]) == -24
    assert min_product_subarray([2, 3]) == 2
    assert min_product_subarray([]) == 0


def test_product_all():
    assert product_of_all([1, 2, 3, 4]) == 24
    assert product_of_all([]) == 1
    assert product_of_all([5, 0]) == 0


def test_ones():
    assert max_ones_product([1, 1, 0, 1, 1, 1]) == 3
    assert max_ones_product([0, 0]) == 0
