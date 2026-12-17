"""اختبارات luna_prime_sieve — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_prime_sieve import (
    count_primes,
    factorization_dict,
    goldbach_pairs,
    is_prime,
    next_prime,
    prev_prime,
    prime_factors,
    primes_between,
    sieve,
)


def test_is_prime():
    assert is_prime(2) is True
    assert is_prime(3) is True
    assert is_prime(4) is False
    assert is_prime(97) is True
    assert is_prime(1) is False
    assert is_prime(0) is False
    assert is_prime(-7) is False


def test_sieve():
    assert sieve(30) == [2, 3, 5, 7, 11, 13, 17, 19, 23, 29]
    assert sieve(1) == []
    assert sieve(2) == [2]


def test_sieve_limit_negative():
    assert sieve(-5) == []


def test_primes_between():
    assert primes_between(10, 30) == [11, 13, 17, 19, 23, 29]
    assert primes_between(14, 16) == []
    assert primes_between(5, 5) == [5]


def test_primes_between_invalid():
    try:
        primes_between(30, 10)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_prime_factors():
    assert prime_factors(12) == [2, 2, 3]
    assert prime_factors(97) == [97]
    assert prime_factors(360) == [2, 2, 2, 3, 3, 5]


def test_prime_factors_invalid():
    for bad in (1, 0, -10):
        try:
            prime_factors(bad)
            assert False, "expected ValueError"
        except ValueError:
            pass


def test_factorization_dict():
    assert factorization_dict(12) == {2: 2, 3: 1}
    assert factorization_dict(8) == {2: 3}


def test_count_primes():
    assert count_primes(10) == 4
    assert count_primes(100) == 25


def test_next_prev_prime():
    assert next_prime(7) == 11
    assert next_prime(13) == 17
    assert prev_prime(20) == 19
    assert prev_prime(3) == 2


def test_prev_prime_invalid():
    try:
        prev_prime(2)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_goldbach():
    assert goldbach_pairs(10) == [(3, 7), (5, 5)]
    assert goldbach_pairs(4) == [(2, 2)]
    try:
        goldbach_pairs(9)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_sieve_matches_direct():
    direct = [n for n in range(2, 200) if is_prime(n)]
    assert sieve(199) == direct
