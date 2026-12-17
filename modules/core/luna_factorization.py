"""luna_factorization — تحليل إلى أعداد أولية.

قوى أولية وأدوات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def prime_factors(n):
        "قائمة العوامل الأولية مع التكرار."
        n = int(n)
        if n <= 1:
                raise ValueError("n must be at least 2")
        factors = []
        remaining = n
        factor = 2
        while factor * factor <= remaining:
                while remaining % factor == 0:
                        factors.append(factor)
                        remaining //= factor
                factor += 1 if factor == 2 else 2
        if remaining > 1:
                factors.append(remaining)
        return factors


def factorization_map(n):
        "قاموس عامل → قوة."
        factors = prime_factors(n)
        out = {}
        for factor in factors:
                out[factor] = out.get(factor, 0) + 1
        return out


def divisor_count_from_factorization(factor_map):
        "عدد القواسم من الخريطة."
        total = 1
        for exponent in factor_map.values():
                total *= exponent + 1
        return total


def divisor_sum_from_factorization(factor_map):
        "مجموع القواسم من الخريطة."
        total = 1
        for prime, exponent in factor_map.items():
            total *= (prime ** (exponent + 1) - 1) // (prime - 1)
        return total


def is_perfect_from_factorization(n):
        "فحص العدد الكامل عبر التحليل."
        n = int(n)
        if n < 2:
                return False
        return divisor_sum_from_factorization(factorization_map(n)) - n == n


def largest_prime_factor(n):
        "أكبر عامل أولي."
        return prime_factors(n)[-1]


def is_squarefree(n):
        "هل خالٍ من المربعات؟"
        return all(exponent == 1 for exponent in factorization_map(n).values())


__all__ = [
        "prime_factors", "factorization_map",
        "divisor_count_from_factorization",
        "divisor_sum_from_factorization", "is_perfect_from_factorization",
        "largest_prime_factor", "is_squarefree",
]
