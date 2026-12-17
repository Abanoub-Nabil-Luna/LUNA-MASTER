"""luna_divisors — قواسم الأعداد وأدواتها.

قواسم وكمال وتوحيد. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def divisors(value):
    "كل القواسم الموجبة مرتبة."
    value = int(value)
    if value <= 0:
        raise ValueError("value must be positive")
    small = []
    large = []
    candidate = 1
    while candidate * candidate <= value:
        if value % candidate == 0:
            small.append(candidate)
            partner = value // candidate
            if partner != candidate:
                large.append(partner)
        candidate += 1
    return small + large[::-1]


def divisor_count(value):
    "عدد القواسم."
    return len(divisors(value))


def proper_divisors(value):
    "القواسم دون العدد نفسه."
    return divisors(value)[:-1]


def is_perfect(value):
    "هل العدد كامل (مجموع قواسمه يساويه)؟"
    value = int(value)
    if value <= 0:
        raise ValueError("value must be positive")
    return sum(proper_divisors(value)) == value


def is_abundant(value):
    "وفير: مجموع القواسم أكبر من العدد."
    value = int(value)
    if value <= 0:
        raise ValueError("value must be positive")
    return sum(proper_divisors(value)) > value


def is_deficient(value):
    "ناقص: مجموع القواسم أصغر من العدد."
    value = int(value)
    if value <= 0:
        raise ValueError("value must be positive")
    return sum(proper_divisors(value)) < value


def common_divisors(a, b):
    "القواسم المشتركة."
    import math
    return divisors(math.gcd(int(a), int(b)) or 1)


def greatest_common_proper_divisor(value):
    "أكبر قاسم صحيح غير ذاتي."
    proper = proper_divisors(value)
    return proper[-1] if proper else 0


def perfect_numbers_until(limit):
    "الأعداد الكاملة حتى حد."
    limit = int(limit)
    out = []
    for candidate in range(2, limit + 1):
        if is_perfect(candidate):
            out.append(candidate)
    return out


__all__ = [
    "divisors", "divisor_count", "proper_divisors", "is_perfect",
    "is_abundant", "is_deficient", "common_divisors",
    "greatest_common_proper_divisor", "perfect_numbers_until",
]
