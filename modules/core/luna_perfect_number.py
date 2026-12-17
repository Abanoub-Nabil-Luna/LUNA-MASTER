"""luna_perfect_number — العدد الكامل.

مجموع القواسم ما عدا العدد. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def divisors_sum(number):
        "مجموع قواسم العدد بما فيها نفسه."
        number = int(number)
        if number <= 0:
                raise ValueError("number must be positive")
        total = 0
        root = int(number ** 0.5)
        for candidate in range(1, root + 1):
                if number % candidate == 0:
                        total += candidate
                        other = number // candidate
                        if other != candidate:
                                total += other
        return total


def is_perfect(number):
        "هل مجموع القواسم (بدونه) يساويه؟"
        number = int(number)
        if number < 2:
                return False
        return divisors_sum(number) == 2 * number


def is_deficient(number):
        "ناقص: مجموع القواسم أقل منه."
        number = int(number)
        if number < 1:
                raise ValueError("number must be positive")
        return divisors_sum(number) < 2 * number


def is_abundant(number):
        "زائد: مجموع القواسم أكبر منه."
        number = int(number)
        if number < 1:
                raise ValueError("number must be positive")
        return divisors_sum(number) > 2 * number


def perfect_numbers_up_to(bound):
        "كل الأعداد الكاملة حتى حد."
        bound = int(bound)
        if bound < 2:
                return []
        return [n for n in range(2, bound + 1) if is_perfect(n)]


def proper_divisors(number):
        "قائمة القواسم الصحيحة (بدون العدد)."
        number = int(number)
        if number <= 0:
                raise ValueError("number must be positive")
        out = []
        root = int(number ** 0.5)
        for candidate in range(1, root + 1):
                if number % candidate == 0:
                        out.append(candidate)
                        other = number // candidate
                        if other != candidate and other != number:
                                out.append(other)
        return sorted(out)


__all__ = [
        "divisors_sum", "is_perfect", "is_deficient",
        "is_abundant", "perfect_numbers_up_to", "proper_divisors",
]
