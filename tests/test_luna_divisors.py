"""اختبارات luna_divisors — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_divisors import (
    common_divisors,
    divisor_count,
    divisors,
    greatest_common_proper_divisor,
    is_abundant,
    is_deficient,
    is_perfect,
    perfect_numbers_until,
    proper_divisors,
)


def test_divisors():
    assert divisors(12) == [1, 2, 3, 4, 6, 12]
    assert divisors(1) == [1]
    assert divisors(7) == [1, 7]


def test_divisors_bad():
    try:
        divisors(0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_divisor_count():
    assert divisor_count(12) == 6
    assert divisor_count(7) == 2


def test_proper_divisors():
    assert proper_divisors(12) == [1, 2, 3, 4, 6]
    assert proper_divisors(1) == []


def test_is_perfect():
    assert is_perfect(6) is True
    assert is_perfect(28) is True
    assert is_perfect(12) is False


def test_is_abundant():
    assert is_abundant(12) is True
    assert is_abundant(7) is False


def test_is_deficient():
    assert is_deficient(7) is True
    assert is_deficient(12) is False


def test_common_divisors():
    assert common_divisors(12, 18) == [1, 2, 3, 6]


def test_greatest_common_proper():
    assert greatest_common_proper_divisor(12) == 6
    assert greatest_common_proper_divisor(7) == 1


def test_perfect_until():
    assert perfect_numbers_until(30) == [6, 28]
