"""اختبارات luna_sieve_segmented — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_sieve_segmented import (
        count_primes_in_range,
        nth_prime_after,
        prime_gaps,
        segmented_sieve,
        simple_sieve,
)


def test_simple_sieve():
        assert simple_sieve(30) == [2, 3, 5, 7, 11, 13, 17, 19, 23, 29]
        assert simple_sieve(1) == []
        assert simple_sieve(2) == [2]


def test_segmented_sieve():
        assert segmented_sieve(10, 30) == [11, 13, 17, 19, 23, 29]
        assert segmented_sieve(0, 10) == [2, 3, 5, 7]


def test_segmented_matches_simple():
        assert segmented_sieve(2, 100) == simple_sieve(100)


def test_segmented_bad_range():
        try:
                segmented_sieve(20, 10)
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_count_primes():
        assert count_primes_in_range(1, 10) == 4
        assert count_primes_in_range(1, 100) == 25


def test_prime_gaps():
        assert prime_gaps(2, 12) == [1, 2, 2, 4]
        assert prime_gaps(5, 5) == []


def test_nth_prime_after():
        assert nth_prime_after(0, 1) == 2
        assert nth_prime_after(0, 5) == 11
        assert nth_prime_after(10, 1) == 11
