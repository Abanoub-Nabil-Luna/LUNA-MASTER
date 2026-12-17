"""luna_sieve_segmented — غربال أولية مجزأ.

حتى حدود كبيرة بذاكرة صغيرة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import math


def simple_sieve(limit):
        "غربال عادي حتى حد."
        limit = int(limit)
        if limit < 2:
                return []
        is_prime = [True] * (limit + 1)
        is_prime[0] = is_prime[1] = False
        for value in range(2, math.isqrt(limit) + 1):
                if is_prime[value]:
                        for multiple in range(value * value, limit + 1, value):
                                is_prime[multiple] = False
        return [value for value, flag in enumerate(is_prime) if flag]


def segmented_sieve(low, high):
        "أعداد أولية في مدى [low, high]."
        low = int(low)
        high = int(high)
        if high < low or low < 0:
                raise ValueError("bad range")
        root = math.isqrt(high)
        base_primes = simple_sieve(max(2, root))
        size = high - low + 1
        is_prime = [True] * size
        for prime in base_primes:
                start = max(prime * prime, ((low + prime - 1) // prime) * prime)
                for multiple in range(start, high + 1, prime):
                        is_prime[multiple - low] = False
        out = []
        for offset, flag in enumerate(is_prime):
                value = low + offset
                if flag and value >= 2:
                        out.append(value)
        return out


def count_primes_in_range(low, high):
        "عدد الأولية في مدى."
        return len(segmented_sieve(low, high))


def prime_gaps(low, high):
        "فجوات بين الأولية المتتالية في مدى."
        primes = segmented_sieve(low, high)
        return [primes[i + 1] - primes[i] for i in range(len(primes) - 1)]


def nth_prime_after(low, n):
        "العدد الأولي رقم n بعد حد."
        n = int(n)
        if n <= 0:
                raise ValueError("n must be positive")
        found = 0
        batch = 1000
        current = max(2, int(low))
        while True:
                primes = segmented_sieve(current, current + batch)
                for prime in primes:
                        if prime >= max(2, int(low)):
                                found += 1
                                if found == n:
                                        return prime
                current += batch + 1


__all__ = ["simple_sieve", "segmented_sieve", "count_primes_in_range", "prime_gaps", "nth_prime_after"]
