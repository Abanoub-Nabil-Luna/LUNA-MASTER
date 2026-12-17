"""اختبارات luna_factorization — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_factorization import (
        divisor_count_from_factorization,
        divisor_sum_from_factorization,
        factorization_map,
        is_perfect_from_factorization,
        is_squarefree,
        largest_prime_factor,
        prime_factors,
)


def test_prime_factors():
        assert prime_factors(12) == [2, 2, 3]
        assert prime_factors(97) == [97]
        assert prime_factors(360) == [2, 2, 2, 3, 3, 5]


def test_prime_factors_bad():
        try:
                prime_factors(1)
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_factorization_map():
        assert factorization_map(360) == {2: 3, 3: 2, 5: 1}


def test_divisor_count():
        assert divisor_count_from_factorization({2: 3, 3: 2, 5: 1}) == 24
        assert divisor_count_from_factorization({7: 1}) == 2


def test_divisor_sum():
        assert divisor_sum_from_factorization({2: 2, 3: 1}) == 28
        assert divisor_sum_from_factorization({12: 1}) == 13


def test_perfect():
        assert is_perfect_from_factorization(28) is True
        assert is_perfect_from_factorization(12) is False


def test_largest_prime_factor():
        assert largest_prime_factor(360) == 5
        assert largest_prime_factor(97) == 97


def test_squarefree():
        assert is_squarefree(30) is True
        assert is_squarefree(12) is False
