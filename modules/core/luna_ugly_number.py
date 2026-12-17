"""luna_ugly_number — الأعداد القبيحة.

قوى 2/3/5 فقط. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations
import heapq


def is_ugly(number):
        "هل عوامله 2 و3 و5 فقط (مع 1)؟"
        number = int(number)
        if number <= 0:
                return False
        for factor in (2, 3, 5):
                while number % factor == 0:
                        number //= factor
        return number == 1


def ugly_numbers(count):
        "أول count أعداد قبيحة."
        count = int(count)
        if count < 0:
                raise ValueError("count must be non-negative")
        if count == 0:
                return []
        ugly = [1]
        i2 = i3 = i5 = 0
        while len(ugly) < count:
                next2 = ugly[i2] * 2
                next3 = ugly[i3] * 3
                next5 = ugly[i5] * 5
                candidate = min(next2, next3, next5)
                ugly.append(candidate)
                if candidate == next2:
                        i2 += 1
                if candidate == next3:
                        i3 += 1
                if candidate == next5:
                        i5 += 1
        return ugly


def nth_ugly(n):
        "العدد القبيح رقم n (من 1)."
        n = int(n)
        if n <= 0:
                raise ValueError("n must be positive")
        return ugly_numbers(n)[-1]


def super_ugly_numbers(count, primes):
        "أعداد قبيحة بعوامّ أولية مخصصة."
        count = int(count)
        primes = sorted(int(p) for p in primes)
        if count < 0:
                raise ValueError("count must be non-negative")
        if not primes:
                return [] if count == 0 else None
        indices = [0] * len(primes)
        values = list(primes)
        out = [1]
        while len(out) < count:
                candidate = min(values)
                out.append(candidate)
                for i in range(len(primes)):
                        if values[i] == candidate:
                                indices[i] += 1
                                values[i] = out[indices[i]] * primes[i]
        return out


def ugly_count_up_to(bound):
        "عدد الأعداد القبيحة حتى حد."
        bound = int(bound)
        if bound < 1:
                return 0
        count = 0
        for value in range(1, bound + 1):
                if is_ugly(value):
                        count += 1
        return count


__all__ = [
        "is_ugly", "ugly_numbers", "nth_ugly",
        "super_ugly_numbers", "ugly_count_up_to",
]
