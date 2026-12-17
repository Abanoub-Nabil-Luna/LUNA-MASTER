"""اختبارات luna_factorize — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_factorize import (
    amicable,
    decimal_to_fraction,
    divisor_count,
    divisors,
    floor_div_mod,
    gcd,
    gcd_list,
    is_coprime,
    is_perfect,
    lcm,
    lcm_list,
    simplify_fraction,
    sum_divisors,
    sum_proper_divisors,
    totient,
)


def test_divisors():
    assert divisors(12) == [1, 2, 3, 4, 6, 12]
    assert divisors(1) == [1]
    assert divisors(7) == [1, 7]


def test_divisors_invalid():
    try:
        divisors(0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_divisor_count():
    assert divisor_count(12) == 6
    assert divisor_count(7) == 2


def test_sum_divisors():
    assert sum_divisors(12) == 28
    assert sum_proper_divisors(12) == 16


def test_perfect_numbers():
    assert is_perfect(6) is True
    assert is_perfect(28) is True
    assert is_perfect(12) is False


def test_gcd():
    assert gcd(12, 18) == 6
    assert gcd(7, 13) == 1
    assert gcd(0, 5) == 5


def test_gcd_zero_zero():
    try:
        gcd(0, 0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_lcm():
    assert lcm(4, 6) == 12
    assert lcm(3, 5) == 15


def test_gcd_lcm_lists():
    assert gcd_list([12, 18, 24]) == 6
    assert lcm_list([2, 3, 4]) == 12


def test_gcd_list_empty():
    try:
        gcd_list([])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_coprime():
    assert is_coprime(8, 9) is True
    assert is_coprime(8, 12) is False


def test_totient():
    assert totient(1) == 1
    assert totient(10) == 4
    assert totient(13) == 12


def test_amicable():
    assert amicable(220, 284) is True
    assert amicable(220, 285) is False


def test_simplify_fraction():
    assert simplify_fraction(6, 8) == (3, 4)
    assert simplify_fraction(-6, 8) == (-3, 4)
    assert simplify_fraction(5, -10) == (-1, 2)


def test_simplify_zero_den():
    try:
        simplify_fraction(1, 0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_decimal_to_fraction():
    num, den = decimal_to_fraction(0.75)
    assert (num, den) == (3, 4)
    num, den = decimal_to_fraction(-2.5)
    assert (num, den) == (-5, 2)


def test_floor_div_mod():
    assert floor_div_mod(7, 3) == (2, 1)
    assert floor_div_mod(-7, 3) == (-3, 2)
    assert floor_div_mod(6, 3) == (2, 0)


def test_floor_div_zero():
    try:
        floor_div_mod(1, 0)
        assert False, "expected ValueError"
    except ValueError:
        pass
