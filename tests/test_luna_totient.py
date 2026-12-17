"""اختبارات luna_totient — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_totient import (
        coprime_count_in_range,
        egyptian_fraction_check,
        is_coprime,
        totient,
        totient_is_prime_test,
        totient_sieve,
)


def test_totient_primes():
        assert totient(1) == 1
        assert totient(7) == 6
        assert totient(13) == 12


def test_totient_composites():
        assert totient(12) == 4
        assert totient(36) == 12
        assert totient(100) == 40


def test_totient_bad():
        try:
                totient(0)
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_totient_sieve():
        phi = totient_sieve(12)
        assert phi[7] == 6
        assert phi[12] == 4
        assert phi[1] == 1


def test_is_coprime():
        assert is_coprime(8, 9) is True
        assert is_coprime(8, 12) is False


def test_coprime_range():
        assert coprime_count_in_range(10, 1, 10) == 4


def test_prime_via_totient():
        assert totient_is_prime_test(11) is True
        assert totient_is_prime_test(12) is False
        assert totient_is_prime_test(1) is False


def test_egyptian_property():
        assert egyptian_fraction_check(12) is True
        assert egyptian_fraction_check(7) is True
