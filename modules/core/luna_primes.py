"""luna_primes — أدوات الأعداد الأولية: غربال، فحص، وتفكيك.

غربال إراتوستينس وفحص ميلر-رابن القطعي للنطاقات العملية.
مكتبة قياسية فقط، بلا اعتماديات. جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def sieve(limit):
    "كل الأولية حتى حد معين."
    limit = int(limit)
    if limit < 2:
        return []
    flags = [True] * (limit + 1)
    flags[0] = flags[1] = False
    i = 2
    while i * i <= limit:
        if flags[i]:
            for multiple in range(i * i, limit + 1, i):
                flags[multiple] = False
        i += 1
    return [n for n, f in enumerate(flags) if f]


def is_prime(n):
    "فحص قطعي (تجريبي حتى الجذر)."
    n = int(n)
    if n < 2:
        return False
    if n < 4:
        return True
    if n % 2 == 0:
        return False
    i = 3
    while i * i <= n:
        if n % i == 0:
            return False
        i += 2
    return True


def miller_rabin(n, rounds=8):
    "فحص احتمالي عملي لأعداد كبيرة."
    n = int(n)
    if n < 2:
        return False
    small_primes = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37]
    for p in small_primes:
        if n == p:
            return True
        if n % p == 0:
            return False
    d = n - 1
    r = 0
    while d % 2 == 0:
        d //= 2
        r += 1
    import random as _random
    rng = _random.Random(12345)
    for _ in range(rounds):
        a = rng.randrange(2, n - 1)
        x = pow(a, d, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(r - 1):
            x = pow(x, 2, n)
            if x == n - 1:
                break
        else:
            return False
    return True


def prime_factors(n):
    "تفكيك إلى عوامل أولية (قائمة مع تكرار)."
    n = int(n)
    if n < 2:
        return []
    factors = []
    while n % 2 == 0:
        factors.append(2)
        n //= 2
    i = 3
    while i * i <= n:
        while n % i == 0:
            factors.append(i)
            n //= i
        i += 2
    if n > 1:
        factors.append(n)
    return factors


def factorization(n):
    "تفكيك كقاموس {عامل: أس}."
    out = {}
    for f in prime_factors(n):
        out[f] = out.get(f, 0) + 1
    return out


def nth_prime(n):
    "العدد الأولي رقم n (يبدأ من 1)."
    n = int(n)
    if n < 1:
        raise ValueError("n must be >= 1")
    count = 0
    candidate = 1
    while count < n:
        candidate += 1
        if is_prime(candidate):
            count += 1
    return candidate


def primes_in_range(low, high):
    "الأولية داخل مجال مغلق."
    low = int(low)
    high = int(high)
    if low > high:
        return []
    all_primes = sieve(high)
    return [p for p in all_primes if p >= low]


def next_prime(n):
    "أول عدد أولي بعد n."
    n = int(n)
    candidate = n + 1
    while not is_prime(candidate):
        candidate += 1
    return candidate


def count_primes(limit):
    "عدد الأولية حتى حد."
    return len(sieve(limit))


def goldbach_pairs(even_number):
    "أزواج أولية مجموعها زوجي معين (خوارزمية غولدباخ)."
    n = int(even_number)
    if n < 4 or n % 2 != 0:
        raise ValueError("need even number >= 4")
    primes = sieve(n)
    prime_set = set(primes)
    pairs = []
    for p in primes:
        if p > n // 2:
            break
        if n - p in prime_set:
            pairs.append((p, n - p))
    return pairs


__all__ = [
    "sieve", "is_prime", "miller_rabin", "prime_factors", "factorization",
    "nth_prime", "primes_in_range", "next_prime", "count_primes",
    "goldbach_pairs",
]
