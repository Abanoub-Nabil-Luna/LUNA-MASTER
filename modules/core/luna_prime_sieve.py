"""luna_prime_sieve — أولية الأعداد وغربال إراتوستين.

فحص وتوليد أولو داخل مدى. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def is_prime(number):
    "فحص أولية مباشر."
    number = int(number)
    if number < 2:
        return False
    if number < 4:
        return True
    if number % 2 == 0:
        return False
    divisor = 3
    while divisor * divisor <= number:
        if number % divisor == 0:
            return False
        divisor += 2
    return True


def sieve(limit):
    "كل الأولويات حتى حد شامل (غربال)."
    limit = int(limit)
    if limit < 2:
        return []
    flags = bytearray([1]) * (limit + 1)
    flags[0] = flags[1] = 0
    value = 2
    while value * value <= limit:
        if flags[value]:
            start = value * value
            flags[start:limit + 1:value] = bytearray(len(range(start, limit + 1, value)))
        value += 1
    return [i for i in range(2, limit + 1) if flags[i]]


def primes_between(low, high):
    "أولويات داخل مدى شامل."
    low = int(low)
    high = int(high)
    if high < low:
        raise ValueError("high below low")
    if high < 2:
        return []
    all_primes = sieve(high)
    return [p for p in all_primes if p >= low]


def prime_factors(number):
    "تحليل إلى عوامل أولية (قائمة مع تكرار)."
    number = int(number)
    if number < 2:
        raise ValueError("need >= 2")
    factors = []
    remaining = number
    divisor = 2
    while divisor * divisor <= remaining:
        while remaining % divisor == 0:
            factors.append(divisor)
            remaining //= divisor
        divisor += 1 if divisor == 2 else 2
    if remaining > 1:
        factors.append(remaining)
    return factors


def factorization_dict(number):
    "العوامل كقاموس: الأساس -> الأسّ."
    result = {}
    for factor in prime_factors(number):
        result[factor] = result.get(factor, 0) + 1
    return result


def count_primes(limit):
    "عدد الأولويات حتى حد."
    return len(sieve(limit))


def next_prime(number):
    "أول عدد أولي أكبر من المدخل."
    number = int(number)
    candidate = number + 1
    while not is_prime(candidate):
        candidate += 1
    return candidate


def prev_prime(number):
    "أول عدد أولي أصغر من المدخل."
    number = int(number)
    if number <= 2:
        raise ValueError("no prime below 2")
    candidate = number - 1
    while candidate >= 2 and not is_prime(candidate):
        candidate -= 1
    if candidate < 2:
        raise ValueError("no prime below 2")
    return candidate


def goldbach_pairs(even_number):
    "أزواج أولية مجموعها عدد زوجي (>=4)."
    even_number = int(even_number)
    if even_number < 4 or even_number % 2 != 0:
        raise ValueError("need even >= 4")
    pairs = []
    for first in range(2, even_number // 2 + 1):
        second = even_number - first
        if is_prime(first) and is_prime(second):
            pairs.append((first, second))
    return pairs


__all__ = [
    "is_prime", "sieve", "primes_between", "prime_factors",
    "factorization_dict", "count_primes", "next_prime", "prev_prime",
    "goldbach_pairs",
]
