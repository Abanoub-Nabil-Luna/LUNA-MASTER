"""luna_mobius — دالة موبيوس ومقلوبات.

μ(n) وأشرطة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def mobius(n):
        "دالة موبيوس μ(n)."
        n = int(n)
        if n <= 0:
                raise ValueError("n must be positive")
        if n == 1:
                return 1
        remaining = n
        distinct = 0
        factor = 2
        while factor * factor <= remaining:
                if remaining % factor == 0:
                        remaining //= factor
                        if remaining % factor == 0:
                                return 0
                        distinct += 1
                factor += 1
        if remaining > 1:
                distinct += 1
        return 1 if distinct % 2 == 0 else -1


def mobius_sieve(limit):
        "قيم μ حتى حد."
        limit = int(limit)
        if limit < 0:
                raise ValueError("limit must be non-negative")
        mu = [1] * (limit + 1)
        if limit >= 0:
                mu[0] = 0
        primes = []
        is_composite = [False] * (limit + 1)
        for value in range(2, limit + 1):
                if not is_composite[value]:
                        primes.append(value)
                        mu[value] = -1
                for prime in primes:
                        composite = value * prime
                        if composite > limit:
                                break
                        is_composite[composite] = True
                        if value % prime == 0:
                                mu[composite] = 0
                                break
                        mu[composite] = -mu[value]
        return mu


def mertens(limit):
        "دالة ميرتنز M(n) = مجموع μ."
        limit = int(limit)
        if limit < 0:
                raise ValueError("limit must be non-negative")
        return sum(mobius(i) for i in range(1, limit + 1))


def squarefree_count(limit):
        "عدد الأعداد الخالية من المربعات ≤ حد."
        limit = int(limit)
        if limit < 0:
                raise ValueError("limit must be non-negative")
        return sum(1 for n in range(1, limit + 1) if mobius(n) != 0)


def mobius_divisor_sum(n):
        "Σ μ(d) على قواسم n (يساوي 1 إذا n=1 وإلا 0)."
        n = int(n)
        if n <= 0:
                raise ValueError("n must be positive")
        total = 0
        for divisor in range(1, n + 1):
                if n % divisor == 0:
                        total += mobius(divisor)
        return total


__all__ = ["mobius", "mobius_sieve", "mertens", "squarefree_count", "mobius_divisor_sum"]
