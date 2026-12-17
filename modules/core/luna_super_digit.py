"""luna_super_digit — الرقم الخارق.

تجميع رقمي متكرر بكفاءة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def super_digit(number):
        "الرقم الخارق: تجميع الأرقام حتى رقم واحد."
        number = int(number)
        if number < 0:
                raise ValueError("number must be non-negative")
        if number < 10:
                return number
        while number >= 10:
                number = sum(int(d) for d in str(number))
        return number


def super_digit_repeated(n, k):
        "الرقم الخارق لسلسلة n مكررة k مرة."
        n = int(n)
        k = int(k)
        if n < 0 or k <= 0:
                raise ValueError("bad input")
        if n == 0:
                return 0
        base = super_digit(n)
        total = base * k
        while total >= 10:
                total = sum(int(d) for d in str(total))
        return total


def super_digit_text(text):
        "الرقم الخارق لسلسلة أرقام."
        text = str(text).strip()
        if not text or not text.isdigit():
                raise ValueError("digits only")
        value = int(text)
        return super_digit(value)


def remainder_nine(number):
        "الرقم الخارق بقاعدة التسعة."
        number = int(number)
        if number < 0:
                raise ValueError("number must be non-negative")
        return 0 if number == 0 else 1 + (number - 1) % 9


def digit_root_chain(number, depth=3):
        "سلسلة التجميع حتى عمق محدد."
        number = int(number)
        if number < 0:
                raise ValueError("number must be non-negative")
        chain = [number]
        for _ in range(int(depth)):
                if chain[-1] < 10:
                        break
                chain.append(sum(int(d) for d in str(chain[-1])))
        return chain


__all__ = [
        "super_digit", "super_digit_repeated", "super_digit_text",
        "remainder_nine", "digit_root_chain",
]
