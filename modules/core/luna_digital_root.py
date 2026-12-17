"""luna_digital_root — الجذر الرقمي.

تجميع الأرقام حتى رقم واحد. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def digital_root(number):
        "الجذر الرقمي: تجميع الأرقام حتى رقم واحد."
        number = int(number)
        if number < 0:
                raise ValueError("number must be non-negative")
        if number == 0:
                return 0
        return 1 + (number - 1) % 9


def digital_sum_steps(number):
        "عدد خطوات التجميع للوصول لرقم واحد."
        number = int(number)
        if number < 0:
                raise ValueError("number must be non-negative")
        steps = 0
        while number >= 10:
                number = sum(int(d) for d in str(number))
                steps += 1
        return steps, number


def additive_persistence(number):
        "الثبات الجمعي: عدد الخطوات فقط."
        return digital_sum_steps(number)[0]


def digit_sum(number):
        "مجموع أرقام العدد (القيمة المطلقة)."
        number = int(number)
        return sum(int(d) for d in str(abs(number)))


def multiplicative_root(number):
        "الجذر الضربي: ضرب الأرقام حتى رقم واحد."
        number = int(number)
        if number < 0:
                raise ValueError("number must be non-negative")
        steps = 0
        while number >= 10:
                product = 1
                for d in str(number):
                        product *= int(d)
                number = product
                steps += 1
        return number


def is_harshad(number):
        "هل يقبل القسمة على مجموع أرقامه؟"
        number = int(number)
        if number <= 0:
                return False
        total = digit_sum(number)
        return number % total == 0


__all__ = [
        "digital_root", "digital_sum_steps", "additive_persistence",
        "digit_sum", "multiplicative_root", "is_harshad",
]
