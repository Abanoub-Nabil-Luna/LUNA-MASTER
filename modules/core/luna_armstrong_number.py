"""luna_armstrong_number — رقم أرمسترونغ.

مجموع قوى الأرقام وفحوصات مشابهة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def is_armstrong(number):
        "هل الرقم مجموع قوى أرقامه بعددها؟"
        number = int(number)
        if number < 0:
                return False
        digits = [int(d) for d in str(number)]
        power = len(digits)
        return number == sum(d ** power for d in digits)


def armstrong_up_to(bound):
        "كل أرقام أرمسترونغ أقل من حد."
        bound = int(bound)
        if bound < 0:
                raise ValueError("bound must be non-negative")
        return [n for n in range(bound) if is_armstrong(n)]


def digit_power_sum(number, power):
        "مجموع قوى الأرقام بقوة معينة."
        number = int(number)
        power = int(power)
        if power <= 0:
                raise ValueError("power must be positive")
        return sum(int(d) ** power for d in str(abs(number)))


def is_disarium(number):
        "مجموع أرقام مرفوعة لمواضعها يساوي الرقم."
        number = int(number)
        if number < 0:
                return False
        return number == sum(int(d) ** (i + 1) for i, d in enumerate(str(number)))


def is_narcissistic_base(number, base):
        "فحص أرمسترونغ في أساس آخر."
        number = int(number)
        base = int(base)
        if number < 0 or base < 2:
                raise ValueError("bad input")
        digits = []
        value = number
        while value:
                digits.append(value % base)
                value //= base
        if not digits:
                digits = [0]
        power = len(digits)
        return number == sum(d ** power for d in digits)


__all__ = [
        "is_armstrong", "armstrong_up_to", "digit_power_sum",
        "is_disarium", "is_narcissistic_base",
]
