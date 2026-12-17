"""luna_happy_number — العدد السعيد.

دورة تجميع مربعات الأرقام. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def _square_digit_sum(number):
        "مجموع مربعات الأرقام."
        total = 0
        while number:
                digit = number % 10
                total += digit * digit
                number //= 10
        return total


def is_happy(number):
        "هل ينتهي العدد إلى 1 في متتالية السعادة؟"
        number = int(number)
        if number <= 0:
                return False
        seen = set()
        while number != 1:
                if number in seen:
                        return False
                seen.add(number)
                number = _square_digit_sum(number)
        return True


def happy_sequence(count):
        "أول count أعداد سعيدة."
        count = int(count)
        if count < 0:
                raise ValueError("count must be non-negative")
        out = []
        value = 1
        while len(out) < count:
                if is_happy(value):
                        out.append(value)
                value += 1
        return out


def unhappy_cycle():
        "الدورة المعروفة للأعداد غير السعيدة."
        value = 4
        cycle = []
        while True:
                if value in cycle:
                        return cycle
                cycle.append(value)
                value = _square_digit_sum(value)


def happiness_steps(number):
        "عدد الخطوات للوصول إلى 1 أو إلى دورة."
        number = int(number)
        if number <= 0:
                raise ValueError("number must be positive")
        steps = 0
        seen = set()
        while number != 1:
                if number in seen:
                        return -1
                seen.add(number)
                number = _square_digit_sum(number)
                steps += 1
        return steps


__all__ = [
        "is_happy", "happy_sequence", "unhappy_cycle", "happiness_steps",
]
