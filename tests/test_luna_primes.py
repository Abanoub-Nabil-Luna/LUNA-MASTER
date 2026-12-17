"""اختبارات luna_primes — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_primes import (
    count_primes,
    factorization,
    goldbach_pairs,
    is_prime,
    miller_rabin,
    next_prime,
    nth_prime,
    prime_factors,
    primes_in_range,
    sieve,
)


def test_sieve_small():
    assert sieve(30) == [2, 3, 5, 7, 11, 13, 17, 19, 23, 29]


def test_sieve_edge():
    assert sieve(1) == []
    assert sieve(2) == [2]


def test_is_prime():
    assert is_prime(2) is True
    assert is_prime(3) is True
    assert is_prime(4) is False
    assert is_prime(97) is True
    assert is_prime(1) is False
    assert is_prime(0) is False
    assert is_prime(-7) is False


def test_miller_rabin_matches_simple():
    for n in [2, 3, 5, 7, 11, 13, 561, 7919, 104729]:
        assert miller_rabin(n) == is_prime(n), n


def test_miller_rabin_carmichael():
    assert miller_rabin(561) is False
    assert miller_rabin(41041) is False


def test_prime_factors():
    assert prime_factors(12) == [2, 2, 3]
    assert prime_factors(97) == [97]
    assert prime_factors(1) == []
    assert prime_factors(360) == [2, 2, 2, 3, 3, 5]


def test_factorization_dict():
    assert factorization(12) == {2: 2, 3: 1}
    assert factorization(8) == {2: 3}


def test_product_of_factors():
    n = 2 * 3 * 3 * 5 * 7
    product = 1
    for f in prime_factors(n):
        product *= f
    assert product == n


def test_nth_prime():
    assert nth_prime(1) == 2
    assert nth_prime(5) == 11
    assert nth_prime(10) == 29


def test_nth_prime_invalid():
    try:
        nth_prime(0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_primes_in_range():
    assert primes_in_range(10, 20) == [11, 13, 17, 19]
    assert primes_in_range(20, 10) == []


def test_next_prime():
    assert next_prime(7) == 11
    assert next_prime(13) == 17
    assert next_prime(1) == 2


def test_count_primes():
    assert count_primes(10) == 4
    assert count_primes(100) == 25


def test_goldbach():
    assert goldbach_pairs(10) == [(3, 7), (5, 5)]
    try:
        goldbach_pairs(9)
        assert False, "expected ValueError"
    except ValueError:
        pass
