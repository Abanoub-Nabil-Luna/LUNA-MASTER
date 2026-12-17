"""luna_self_dividing — الأعداد ذاتية القسمة.

قابلية القسمة على أرقام العدد نفسه. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def is_self_dividing(number):
        "هل يقبل القسمة على كل أرقامه غير الصفرية؟"
        number = int(number)
        if number <= 0:
                return False
        value = number
        while value:
                digit = value % 10
                if digit == 0 or number % digit != 0:
                        return False
                value //= 10
        return True


def self_dividing_range(left, right):
        "كل الأعداد ذاتية القسمة في مجال شامل."
        left = int(left)
        right = int(right)
        if left > right:
                return []
        return [n for n in range(left, right + 1) if is_self_dividing(n)]


def contains_zero_digit(number):
        "هل يحوي العدد صفرًا؟"
        return "0" in str(abs(int(number)))


def digit_product(number):
        "حاصل ضرب أرقام العدد."
        number = abs(int(number))
        product = 1
        if number == 0:
                return 0
        while number:
                product *= number % 10
                number //= 10
        return product


def digits_all_distinct(number):
        "هل أرقام العدد كلها مختلفة؟"
        digits = str(abs(int(number)))
        return len(set(digits)) == len(digits)


__all__ = [
        "is_self_dividing", "self_dividing_range", "contains_zero_digit",
        "digit_product", "digits_all_distinct",
]
