"""luna_fibonacci — متتاليات فيبوناتشي ولوكاس.

توليد واختبار وفهرسة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def sequence(count):
    "أول n حدًا من فيبوناتشي."
    count = int(count)
    if count < 0:
        raise ValueError("count must be >= 0")
    out = []
    a, b = 0, 1
    for _ in range(count):
        out.append(a)
        a, b = b, a + b
    return out


def nth(index):
    "الحد ذو الفهرس (0-based)."
    index = int(index)
    if index < 0:
        raise ValueError("index must be >= 0")
    a, b = 0, 1
    for _ in range(index):
        a, b = b, a + b
    return a


def up_to(limit):
    "كل الحدود <= limit."
    limit = int(limit)
    if limit < 0:
        raise ValueError("limit must be >= 0")
    out = []
    a, b = 0, 1
    while a <= limit:
        out.append(a)
        a, b = b, a + b
    return out


def is_fibonacci(number):
    "هل العدد حد فيبوناتشي؟"
    number = int(number)
    if number < 0:
        return False
    a, b = 0, 1
    while a < number:
        a, b = b, a + b
    return a == number


def index_of(number):
    "فهرس الحد أو None."
    number = int(number)
    if number < 0:
        raise ValueError("negative number")
    a, b = 0, 1
    index = 0
    while a < number:
        a, b = b, a + b
        index += 1
    return index if a == number else None


def lucas(count):
    "متتالية لوكاس."
    count = int(count)
    if count < 0:
        raise ValueError("count must be >= 0")
    out = []
    a, b = 2, 1
    for _ in range(count):
        out.append(a)
        a, b = b, a + b
    return out


def zeckendorf(number):
    "تمثيل زيكندورف: مجموع حدود غير متتالية."
    number = int(number)
    if number <= 0:
        raise ValueError("need positive number")
    fibs = up_to(number)[2:]
    parts = []
    remaining = number
    for fib in reversed(fibs):
        if fib <= remaining:
            parts.append(fib)
            remaining -= fib
        if remaining == 0:
            break
    if remaining != 0:
        raise ValueError("zeckendorf failed")
    return parts


def ratio_approx(index):
    "تقريب النسبة الذهبية من حدود متتالية."
    index = int(index)
    if index < 2:
        raise ValueError("index must be >= 2")
    return round(nth(index) / nth(index - 1), 6)


def sum_even(limit):
    "مجموع الحدود الزوجية حتى حد."
    return sum(x for x in up_to(limit) if x % 2 == 0)


def memo_fib(index, cache=None):
    "فهرس بذاكرة (يوضح النمط بلا مكتبات)."
    if cache is None:
        cache = {}
    index = int(index)
    if index < 0:
        raise ValueError("index must be >= 0")
    if index in cache:
        return cache[index]
    if index < 2:
        return index
    result = memo_fib(index - 1, cache) + memo_fib(index - 2, cache)
    cache[index] = result
    return result


__all__ = [
    "sequence", "nth", "up_to", "is_fibonacci", "index_of", "lucas",
    "zeckendorf", "ratio_approx", "sum_even", "memo_fib",
]
