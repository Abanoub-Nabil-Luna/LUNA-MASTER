"""اختبارات luna_digit_root — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_digit_root import (
    additive_persistence,
    count_digit,
    digit_product,
    digit_sum,
    digital_root,
    digital_root_formula,
)


def test_digit_sum():
    assert digit_sum(123) == 6
    assert digit_sum(-45) == 9
    assert digit_sum(0) == 0


def test_root():
    assert digital_root(38) == 2
    assert digital_root(942) == 6
    assert digital_root(7) == 7
    assert digital_root(0) == 0


def test_root_formula():
    for value in (0, 5, 38, 942, 199):
        assert digital_root(value) == digital_root_formula(value)


def test_persistence():
    assert additive_persistence(38) == 2
    assert additive_persistence(7) == 0
    assert additive_persistence(10) == 1


def test_count_digit():
    assert count_digit(111, 1) == 3
    assert count_digit(-101, 1) == 2
    assert count_digit(505, 7) == 0


def test_product():
    assert digit_product(234) == 24
    assert digit_product(105) == 0
    assert digit_product(7) == 7
