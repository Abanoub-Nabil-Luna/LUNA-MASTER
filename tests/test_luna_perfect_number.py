"""اختبارات luna_perfect_number — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_perfect_number import (
    divisors_sum,
    is_abundant,
    is_deficient,
    is_perfect,
    perfect_numbers_up_to,
    proper_divisors,
)


def test_divisors_sum():
    assert divisors_sum(6) == 12
    assert divisors_sum(12) == 28
    assert divisors_sum(1) == 1
    assert divisors_sum(28) == 56


def test_perfect():
    assert is_perfect(6) is True
    assert is_perfect(28) is True
    assert is_perfect(496) is True
    assert is_perfect(12) is False
    assert is_perfect(1) is False


def test_classify():
    assert is_deficient(8) is True
    assert is_abundant(12) is True
    assert is_deficient(12) is False
    assert is_abundant(8) is False


def test_up_to():
    assert perfect_numbers_up_to(100) == [6, 28]
    assert perfect_numbers_up_to(500) == [6, 28, 496]
    assert perfect_numbers_up_to(5) == []


def test_proper():
    assert proper_divisors(12) == [1, 2, 3, 4, 6]
    assert proper_divisors(7) == [1]
    assert proper_divisors(6) == [1, 2, 3]


def test_bad():
    try:
        divisors_sum(0)
        assert False, "expected ValueError"
    except ValueError:
        pass
