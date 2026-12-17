"""luna_lcm_gcd — القاسم المشترك الأكبر والمضرب المشترك الأصغر.

إقليدية موسعة وبίζو. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def gcd(a, b):
    "القاسم المشترك الأكبر لعددين."
    a = abs(int(a))
    b = abs(int(b))
    while b:
        a, b = b, a % b
    return a


def gcd_many(values):
    "قاسم مشترك لقائمة."
    values = [int(v) for v in values]
    if not values:
        raise ValueError("empty list")
    result = abs(values[0])
    for value in values[1:]:
        result = gcd(result, value)
        if result == 1:
            break
    return result


def lcm(a, b):
    "المضرب المشترك الأصغر."
    a = int(a)
    b = int(b)
    if a == 0 or b == 0:
        raise ValueError("lcm undefined for zero")
    return abs(a * b) // gcd(a, b)


def lcm_many(values):
    "مضرب مشترك لقائمة."
    values = [int(v) for v in values]
    if not values:
        raise ValueError("empty list")
    if any(v == 0 for v in values):
        raise ValueError("lcm undefined for zero")
    result = abs(values[0])
    for value in values[1:]:
        result = lcm(result, value)
    return result


def extended_gcd(a, b):
    "إقليدية موسعة: (g، x، y) بحيث ax + by = g."
    a = int(a)
    b = int(b)
    old_r, r = a, b
    old_s, s = 1, 0
    old_t, t = 0, 1
    while r != 0:
        quotient = old_r // r
        old_r, r = r, old_r - quotient * r
        old_s, s = s, old_s - quotient * s
        old_t, t = t, old_t - quotient * t
    if old_r < 0:
        return -old_r, -old_s, -old_t
    return old_r, old_s, old_t


def mod_inverse(a, m):
    "المعكوس الضربي بترديد."
    g, x, _ = extended_gcd(a, m)
    if g != 1:
        raise ValueError("no modular inverse")
    return x % m


def coprime(a, b):
    "هل العددان متباينان الأولية؟"
    return gcd(a, b) == 1


def is_divisible(a, b):
    "هل b يقسم a؟"
    b = int(b)
    if b == 0:
        raise ValueError("division by zero")
    return int(a) % b == 0


def common_divisors(a, b):
    "كل قواسم مشتركة."
    limit = gcd(a, b)
    return [d for d in range(1, limit + 1) if limit % d == 0]


def reduce_fraction(numerator, denominator):
    "يبسط كسرًا إلى (بسط، مقام) بمقام موجب."
    numerator = int(numerator)
    denominator = int(denominator)
    if denominator == 0:
        raise ValueError("zero denominator")
    g = gcd(numerator, denominator)
    reduced_n = numerator // g
    reduced_d = denominator // g
    if reduced_d < 0:
        reduced_n, reduced_d = -reduced_n, -reduced_d
    return reduced_n, reduced_d


def bezout_identity_check(a, b):
    "يتحقق من متطابقة بيزو."
    g, x, y = extended_gcd(a, b)
    return x * int(a) + y * int(b) == g


__all__ = [
    "gcd", "gcd_many", "lcm", "lcm_many", "extended_gcd", "mod_inverse",
    "coprime", "is_divisible", "common_divisors", "reduce_fraction",
    "bezout_identity_check",
]
