"""luna_factorial — المضروب والتوافيق والتباديل.

قيم دقيقة بأعداد صحيحة كبيرة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def factorial(number):
    "المضروب."
    number = int(number)
    if number < 0:
        raise ValueError("negative factorial")
    result = 1
    for value in range(2, number + 1):
        result *= value
    return result


def double_factorial(number):
    "المضروب المزدوج n!!."
    number = int(number)
    if number < 0:
        raise ValueError("negative value")
    result = 1
    for value in range(number, 0, -2):
        result *= value
    return result


def falling_factorial(number, k):
    "المضروب المتناقص n(k)."
    number = int(number)
    k = int(k)
    if k < 0 or k > number:
        raise ValueError("bad k")
    result = 1
    for value in range(number - k + 1, number + 1):
        result *= value
    return result


def rising_factorial(number, k):
    "المضروب المتصاعد."
    number = int(number)
    k = int(k)
    if k < 0:
        raise ValueError("bad k")
    result = 1
    for value in range(number, number + k):
        result *= value
    return result


def permutation(n, r):
    "التباديل P(n,r)."
    n = int(n)
    r = int(r)
    if r < 0 or r > n:
        raise ValueError("bad r")
    return falling_factorial(n, r)


def combination(n, r):
    "التوافيق C(n,r)."
    n = int(n)
    r = int(r)
    if r < 0 or r > n:
        raise ValueError("bad r")
    r = min(r, n - r)
    result = 1
    for value in range(1, r + 1):
        result = result * (n - r + value) // value
    return result


def catalan(number):
    "عدد كتالان."
    number = int(number)
    if number < 0:
        raise ValueError("negative")
    return combination(2 * number, number) // (number + 1)


def trailing_zeros_factorial(number):
    "عدد الأصفار اللاحقة في n!."
    number = int(number)
    if number < 0:
        raise ValueError("negative")
    count = 0
    power = 5
    while power <= number:
        count += number // power
        power *= 5
    return count


def digits_of_factorial(number):
    "عدد خانات n!."
    if int(number) < 0:
        raise ValueError("negative")
    return len(str(factorial(number)))


def binomial_row(number):
    "صف مثلث باسكال رقم n."
    number = int(number)
    if number < 0:
        raise ValueError("negative")
    return [combination(number, r) for r in range(number + 1)]


def pascal_triangle(rows):
    "مثلث باسكال كاملًا بعدد صفوف."
    rows = int(rows)
    if rows < 0:
        raise ValueError("negative rows")
    return [binomial_row(r) for r in range(rows)]


def multinomial(*groups):
    "معامل متعدد الحدود لأحجام مجموعات."
    groups = [int(g) for g in groups]
    if any(g < 0 for g in groups):
        raise ValueError("negative group")
    total = sum(groups)
    result = factorial(total)
    for size in groups:
        result //= factorial(size)
    return result


__all__ = [
    "factorial", "double_factorial", "falling_factorial", "rising_factorial",
    "permutation", "combination", "catalan", "trailing_zeros_factorial",
    "digits_of_factorial", "binomial_row", "pascal_triangle", "multinomial",
]
