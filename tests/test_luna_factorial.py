"""اختبارات luna_factorial — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_factorial import (
    binomial_row,
    catalan,
    combination,
    digits_of_factorial,
    double_factorial,
    falling_factorial,
    factorial,
    multinomial,
    pascal_triangle,
    permutation,
    rising_factorial,
    trailing_zeros_factorial,
)


def test_factorial():
    assert factorial(0) == 1
    assert factorial(1) == 1
    assert factorial(5) == 120
    assert factorial(10) == 3628800


def test_factorial_negative():
    try:
        factorial(-1)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_double_factorial():
    assert double_factorial(0) == 1
    assert double_factorial(1) == 1
    assert double_factorial(5) == 15
    assert double_factorial(6) == 48


def test_falling_factorial():
    assert falling_factorial(5, 2) == 20
    assert falling_factorial(5, 0) == 1
    assert falling_factorial(5, 5) == 120


def test_falling_bad_k():
    try:
        falling_factorial(3, 5)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_rising_factorial():
    assert rising_factorial(3, 2) == 12
    assert rising_factorial(2, 0) == 1


def test_permutation():
    assert permutation(5, 2) == 20
    assert permutation(4, 4) == 24


def test_permutation_bad():
    try:
        permutation(3, 7)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_combination():
    assert combination(5, 2) == 10
    assert combination(10, 3) == 120
    assert combination(6, 0) == 1
    assert combination(6, 6) == 1


def test_catalan():
    assert catalan(0) == 1
    assert catalan(1) == 1
    assert catalan(3) == 5
    assert catalan(5) == 42


def test_trailing_zeros():
    assert trailing_zeros_factorial(5) == 1
    assert trailing_zeros_factorial(25) == 6
    assert trailing_zeros_factorial(100) == 24


def test_digits_of_factorial():
    assert digits_of_factorial(5) == 3
    assert digits_of_factorial(10) == 7


def test_binomial_row():
    assert binomial_row(4) == [1, 4, 6, 4, 1]


def test_pascal_triangle():
    triangle = pascal_triangle(3)
    assert triangle == [[1], [1, 1], [1, 2, 1]]


def test_multinomial():
    assert multinomial(2, 3) == 10
    assert multinomial(1, 1, 1) == 6
    assert multinomial(0, 4) == 1
