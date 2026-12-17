"""luna_totient — دالة أويلر للتوافقية.

φ(n) بعدد Coprime ≤ n. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def totient(n):
        "دالة أويلر φ(n)."
        n = int(n)
        if n <= 0:
                raise ValueError("n must be positive")
        result = n
        remaining = n
        factor = 2
        while factor * factor <= remaining:
                if remaining % factor == 0:
                        while remaining % factor == 0:
                                remaining //= factor
                        result -= result // factor
                factor += 1
        if remaining > 1:
                result -= result // remaining
        return result


def totient_sieve(limit):
        "قيم φ لكل عدد حتى حد."
        limit = int(limit)
        if limit < 0:
                raise ValueError("limit must be non-negative")
        phi = list(range(limit + 1))
        for value in range(2, limit + 1):
                if phi[value] == value:
                        for multiple in range(value, limit + 1, value):
                                phi[multiple] -= phi[multiple] // value
        return phi


def is_coprime(a, b):
        "هل العددان متوافقان؟"
        import math
        return math.gcd(abs(int(a)), abs(int(b))) == 1


def coprime_count_in_range(n, low, high):
        "عدد المتوافقات مع n في مدى."
        n = abs(int(n))
        low = max(1, int(low))
        high = int(high)
        count = 0
        for candidate in range(low, high + 1):
                if is_coprime(n, candidate):
                        count += 1
        return count


def totient_is_prime_test(n):
        "فحص أولية عبر φ(n)=n-1 (بطيء لكن صحيح)."
        n = int(n)
        if n < 2:
                return False
        return totient(n) == n - 1


def egyptian_fraction_check(n):
        "فحص خاصية Σφ(d)=n لكل قواسم n."
        n = int(n)
        if n <= 0:
                raise ValueError("n must be positive")
        total = 0
        for divisor in range(1, n + 1):
                if n % divisor == 0:
                        total += totient(divisor)
        return total == n


__all__ = [
        "totient", "totient_sieve", "is_coprime",
        "coprime_count_in_range", "totient_is_prime_test",
        "egyptian_fraction_check",
]
