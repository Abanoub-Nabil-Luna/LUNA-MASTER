"""اختبارات luna_product_except_self — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_product_except_self import (
    left_products,
    prefix_products,
    product_except_self,
    product_except_self_with_zero,
    right_products,
)


def test_product_except():
    assert product_except_self([1, 2, 3, 4]) == [24, 12, 8, 6]
    assert product_except_self([5]) == [1]
    assert product_except_self([]) == []
    assert product_except_self([2, 3]) == [3, 2]


def test_with_zero():
    assert product_except_self_with_zero([1, 0, 3, 4]) == [0, 12, 0, 0]
    assert product_except_self_with_zero([0, 0]) == [0, 0]
    assert product_except_self_with_zero([2, 3]) == [3, 2]


def test_agreement():
    samples = [[1, 2, 3], [4, 5, 6], [1, 1, 1]]
    for sample in samples:
        assert product_except_self(list(sample)) == product_except_self_with_zero(list(sample))


def test_sides():
    assert left_products([2, 3, 4]) == [1, 2, 6]
    assert right_products([2, 3, 4]) == [12, 4, 1]
    assert prefix_products([2, 3, 4]) == [2, 6, 24]
