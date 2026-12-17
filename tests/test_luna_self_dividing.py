"""اختبارات luna_self_dividing — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_self_dividing import (
    contains_zero_digit,
    digit_product,
    digits_all_distinct,
    is_self_dividing,
    self_dividing_range,
)


def test_self_dividing():
    assert is_self_dividing(128) is True
    assert is_self_dividing(12) is True
    assert is_self_dividing(26) is False
    assert is_self_dividing(101) is False
    assert is_self_dividing(0) is False
    assert is_self_dividing(-12) is False
    assert is_self_dividing(7) is True


def test_range():
    assert self_dividing_range(1, 22) == [1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 12, 15, 22]
    assert self_dividing_range(5, 3) == []
    assert self_dividing_range(10, 10) == []


def test_zero():
    assert contains_zero_digit(105) is True
    assert contains_zero_digit(123) is False
    assert contains_zero_digit(-90) is True


def test_product():
    assert digit_product(234) == 24
    assert digit_product(0) == 0
    assert digit_product(-15) == 5
    assert digit_product(9) == 9


def test_distinct():
    assert digits_all_distinct(123) is True
    assert digits_all_distinct(112) is False
    assert digits_all_distinct(-12) is True
