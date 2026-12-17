"""اختبارات luna_digital_root — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_digital_root import (
    additive_persistence,
    digit_sum,
    digital_root,
    digital_sum_steps,
    is_harshad,
    multiplicative_root,
)


def test_root():
    assert digital_root(38) == 2
    assert digital_root(9) == 9
    assert digital_root(0) == 0
    assert digital_root(199) == 1
    assert digital_root(123456789) == 9


def test_steps():
    assert digital_sum_steps(38) == (1, 2)
    assert digital_sum_steps(999) == (2, 9)
    assert digital_sum_steps(5) == (0, 5)
    assert digital_sum_steps(0) == (0, 0)


def test_persistence():
    assert additive_persistence(38) == 1
    assert additive_persistence(199) == 2
    assert additive_persistence(7) == 0


def test_digit_sum():
    assert digit_sum(123) == 6
    assert digit_sum(-45) == 9
    assert digit_sum(0) == 0


def test_multiplicative():
    assert multiplicative_root(39) == 4
    assert multiplicative_root(999) == 8
    assert multiplicative_root(5) == 5


def test_harshad():
    assert is_harshad(18) is True
    assert is_harshad(19) is False
    assert is_harshad(0) is False
    assert is_harshad(21) is True
