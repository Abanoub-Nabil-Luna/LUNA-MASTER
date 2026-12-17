"""اختبارات luna_fraction_ops — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_fraction_ops import (
    Fraction,
    lcm_fraction,
    mixed_number,
)


def test_init_simplifies():
    assert Fraction(2, 4) == Fraction(1, 2)
    assert Fraction(-2, 4) == Fraction(-1, 2)
    assert Fraction(3, -9) == Fraction(-1, 3)


def test_init_zero_denominator():
    try:
        Fraction(1, 0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_add_sub():
    assert Fraction(1, 2) + Fraction(1, 3) == Fraction(5, 6)
    assert Fraction(1, 2) - Fraction(1, 3) == Fraction(1, 6)


def test_mul_div():
    assert Fraction(2, 3) * Fraction(3, 4) == Fraction(1, 2)
    assert Fraction(1, 2) / Fraction(3, 4) == Fraction(2, 3)


def test_div_zero():
    try:
        Fraction(1, 2) / Fraction(0)
        assert False, "expected ZeroDivisionError"
    except ZeroDivisionError:
        pass


def test_compare():
    assert (Fraction(1, 2) < Fraction(2, 3)) is True
    assert Fraction(1, 2) == 0.5


def test_repr():
    assert repr(Fraction(3, 1)) == "3"
    assert repr(Fraction(1, 2)) == "1/2"


def test_value_and_proper():
    assert Fraction(1, 2).value() == 0.5
    assert Fraction(1, 2).is_proper() is True
    assert Fraction(3, 2).is_proper() is False


def test_lcm_fraction():
    assert lcm_fraction(Fraction(1, 2), Fraction(1, 3)) == Fraction(3, 1)


def test_mixed():
    assert mixed_number(Fraction(7, 2)) == "3 و 1/2"
    assert mixed_number(Fraction(4, 2)) == "2"
    assert mixed_number(Fraction(1, 2)) == "1/2"
