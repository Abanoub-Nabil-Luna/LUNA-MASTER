"""luna_factorize — أدوات القسمة والتحليل: قواسم، GCD/LCM، وكمال.

قواسم، مجموع قواسم، أعداد مثالية، وأعداد صديقة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import math as _math


def divisors(n):
    "كل قواسم عدد موجب."
    n = int(n)
    if n <= 0:
        raise ValueError("n must be positive")
    out = []
    i = 1
    while i * i <= n:
        if n % i == 0:
            out.append(i)
            if i != n // i:
                out.append(n // i)
        i += 1
    return sorted(out)


def divisor_count(n):
    "عدد القواسم."
    return len(divisors(n))


def sum_divisors(n):
    "مجموع القواسم بما فيها n."
    return sum(divisors(n))


def sum_proper_divisors(n):
    "مجموع القواسم بلا n."
    return sum_divisors(n) - n


def is_perfect(n):
    "عدد مثالي = مجموع قواسمه الخاصة."
    n = int(n)
    return n > 0 and sum_proper_divisors(n) == n


def gcd(a, b):
    "أكبر قاسم مشترك."
    a, b = abs(int(a)), abs(int(b))
    if a == 0 and b == 0:
        raise ValueError("gcd(0, 0) undefined")
    while b:
        a, b = b, a % b
    return a


def lcm(a, b):
    "أصغر مضاعف مشترك."
    a, b = int(a), int(b)
    if a == 0 or b == 0:
        raise ValueError("lcm with zero undefined")
    return abs(a * b) // gcd(a, b)


def gcd_list(numbers):
    "GCD لقائمة."
    if not numbers:
        raise ValueError("empty list")
    result = int(numbers[0])
    for x in numbers[1:]:
        result = gcd(result, int(x))
    return result


def lcm_list(numbers):
    "LCM لقائمة."
    if not numbers:
        raise ValueError("empty list")
    result = int(numbers[0])
    for x in numbers[1:]:
        result = lcm(result, int(x))
    return result


def is_coprime(a, b):
    "هل العددان متباعدان؟"
    return gcd(a, b) == 1


def totient(n):
    "دالة أويلر φ(n)."
    n = int(n)
    if n <= 0:
        raise ValueError("n must be positive")
    result = n
    i = 2
    temp = n
    while i * i <= temp:
        if temp % i == 0:
            while temp % i == 0:
                temp //= i
            result -= result // i
        i += 1
    if temp > 1:
        result -= result // temp
    return result


def amicable(a, b):
    "هل العددان صديقان؟"
    return a != b and sum_proper_divisors(a) == b and sum_proper_divisors(b) == a


def simplify_fraction(num, den):
    "يبسط كسرًا إلى (بسط، مقام) مع إشارة موحدة."
    num, den = int(num), int(den)
    if den == 0:
        raise ValueError("denominator cannot be zero")
    sign = -1 if (num < 0) != (den < 0) else 1
    num, den = abs(num), abs(den)
    g = gcd(num, den)
    return sign * num // g, den // g


def decimal_to_fraction(x, max_den=10000):
    "يقرب عددًا عشريًا لكسر مبسط."
    x = float(x)
    if x != x or x in (float("inf"), float("-inf")):
        raise ValueError("cannot convert non-finite")
    sign = -1 if x < 0 else 1
    x = abs(x)
    best_num, best_den = 0, 1
    best_err = float("inf")
    for den in range(1, max_den + 1):
        num = round(x * den)
        err = abs(x - num / den)
        if err < best_err:
            best_err = err
            best_num, best_den = int(num), den
        if err == 0:
            break
    return sign * best_num, best_den


def floor_div_mod(a, b):
    "قسمة أرضية صحيحة تُرجع (خارج، باقي) بباقي غير سالب."
    a, b = int(a), int(b)
    if b == 0:
        raise ValueError("division by zero")
    q = _math.floor(a / b)
    return q, a - q * b


__all__ = [
    "divisors", "divisor_count", "sum_divisors", "sum_proper_divisors",
    "is_perfect", "gcd", "lcm", "gcd_list", "lcm_list", "is_coprime",
    "totient", "amicable", "simplify_fraction", "decimal_to_fraction",
    "floor_div_mod",
]
