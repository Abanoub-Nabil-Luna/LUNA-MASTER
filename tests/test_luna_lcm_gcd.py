"""اختبارات luna_lcm_gcd — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_lcm_gcd import (
    bezout_identity_check,
    common_divisors,
    coprime,
    extended_gcd,
    gcd,
    gcd_many,
    is_divisible,
    lcm,
    lcm_many,
    mod_inverse,
    reduce_fraction,
)


def test_gcd():
    assert gcd(48, 18) == 6
    assert gcd(18, 48) == 6
    assert gcd(-12, 8) == 4
    assert gcd(7, 13) == 1
    assert gcd(0, 5) == 5


def test_gcd_many():
    assert gcd_many([12, 18, 24]) == 6
    assert gcd_many([5]) == 5
    assert gcd_many([7, 14, 21]) == 7


def test_gcd_many_empty():
    try:
        gcd_many([])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_lcm():
    assert lcm(4, 6) == 12
    assert lcm(3, 5) == 15
    assert lcm(-4, 6) == 12


def test_lcm_zero():
    try:
        lcm(0, 5)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_lcm_many():
    assert lcm_many([2, 3, 4]) == 12
    assert lcm_many([6, 10]) == 30


def test_extended_gcd():
    g, x, y = extended_gcd(240, 46)
    assert g == 2
    assert 240 * x + 46 * y == g


def test_mod_inverse():
    assert mod_inverse(3, 11) == 4
    try:
        mod_inverse(4, 8)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_coprime():
    assert coprime(8, 9) is True
    assert coprime(8, 12) is False


def test_is_divisible():
    assert is_divisible(12, 3) is True
    assert is_divisible(12, 5) is False


def test_is_divisible_zero():
    try:
        is_divisible(5, 0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_common_divisors():
    assert common_divisors(12, 18) == [1, 2, 3, 6]


def test_reduce_fraction():
    assert reduce_fraction(8, 12) == (2, 3)
    assert reduce_fraction(-8, 12) == (-2, 3)
    assert reduce_fraction(8, -12) == (-2, 3)


def test_reduce_zero_denominator():
    try:
        reduce_fraction(1, 0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_bezout_check():
    assert bezout_identity_check(240, 46) is True
    assert bezout_identity_check(17, 13) is True
