"""اختبارات luna_digit_sum — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_digit_sum import (
    digit_histogram,
    digit_product,
    digit_sum,
    digit_sum_persistence,
    digital_root,
    digital_root_fast,
    divisible_by_3,
    divisible_by_9,
    happy_until,
    is_happy,
    missing_digit,
    number_from_digits,
)


def test_digit_sum():
    assert digit_sum(123) == 6
    assert digit_sum(-45) == 9
    assert digit_sum(0) == 0


def test_digital_root():
    assert digital_root(9875) == 2
    assert digital_root(942) == 6
    assert digital_root(0) == 0


def test_digital_root_fast_matches():
    for value in (0, 5, 42, 9875, 123456):
        assert digital_root_fast(value) == digital_root(value)


def test_is_happy():
    assert is_happy(19) is True
    assert is_happy(7) is True
    assert is_happy(2) is False
    assert is_happy(4) is False


def test_happy_until():
    out = happy_until(10)
    assert out == [1, 7, 10]


def test_digit_product():
    assert digit_product(234) == 24
    assert digit_product(105) == 0


def test_persistence():
    assert digit_sum_persistence(199) == 3
    assert digit_sum_persistence(5) == 0


def test_divisible_by_3():
    assert divisible_by_3(123) is True
    assert divisible_by_3(124) is False
    assert divisible_by_3(0) is True


def test_divisible_by_9():
    assert divisible_by_9(81) is True
    assert divisible_by_9(82) is False
    assert divisible_by_9(0) is True


def test_digit_histogram():
    out = digit_histogram("a1b2c1")
    assert out["1"] == 2
    assert out["2"] == 1
    assert out["9"] == 0


def test_missing_digit():
    assert missing_digit(102) == 3
    assert missing_digit(1234567890) is None


def test_number_from_digits():
    assert number_from_digits([1, 2, 3]) == 123
    assert number_from_digits([0, 5]) == 5


def test_number_from_digits_bad():
    try:
        number_from_digits([1, 12])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_negative_consistency():
    assert digit_sum(-9875) == digit_sum(9875)
    assert digital_root(-9875) == 2
