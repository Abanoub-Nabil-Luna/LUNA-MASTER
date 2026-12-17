"""luna_digit_root — الجذر الرقمي.

مجموع الأرقام المتكرر حتى رقم واحد. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def digit_sum(value):
        "مجموع أرقام العدد."
        value = int(value)
        return sum(int(ch) for ch in str(abs(value)))


def digital_root(value):
        "الجذر الرقمي بالتكرار حتى رقم واحد."
        value = int(value)
        if value < 0:
                raise ValueError("negative")
        while value >= 10:
                value = digit_sum(value)
        return value


def digital_root_formula(value):
        "الجذر الرقمي بصيغة 1 + (n-1) mod 9."
        value = int(value)
        if value < 0:
                raise ValueError("negative")
        if value == 0:
                return 0
        return 1 + (value - 1) % 9


def additive_persistence(value):
        "عدد خطوات الوصول للجذر الرقمي."
        value = int(value)
        if value < 0:
                raise ValueError("negative")
        steps = 0
        while value >= 10:
                value = digit_sum(value)
                steps += 1
        return steps


def count_digit(value, digit):
        "عدد مرات ظهور رقم معين."
        digit = int(digit)
        if not 0 <= digit <= 9:
                raise ValueError("digit must be 0..9")
        return str(abs(int(value))).count(str(digit))


def digit_product(value):
        "حاصل ضرب الأرقام."
        value = int(value)
        product = 1
        for ch in str(abs(value)):
                product *= int(ch)
        return product


__all__ = [
        "digit_sum", "digital_root", "digital_root_formula",
        "additive_persistence", "count_digit", "digit_product",
]
