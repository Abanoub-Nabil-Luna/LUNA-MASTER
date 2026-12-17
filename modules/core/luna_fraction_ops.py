"""luna_fraction_ops — عمليات كسور بحصص.

جمع وطرح وضرب وقسمة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import math


class Fraction:
        "كسر مبسط غير قابل للتعديل."

        def __init__(self, numerator, denominator=1):
                numerator = int(numerator)
                denominator = int(denominator)
                if denominator == 0:
                        raise ValueError("zero denominator")
                if denominator < 0:
                        numerator, denominator = -numerator, -denominator
                divisor = math.gcd(abs(numerator), denominator)
                self.numerator = numerator // divisor
                self.denominator = denominator // divisor

        def __add__(self, other):
                other = _coerce(other)
                return Fraction(
                        self.numerator * other.denominator + other.numerator * self.denominator,
                        self.denominator * other.denominator,
                )

        def __sub__(self, other):
                other = _coerce(other)
                return Fraction(
                        self.numerator * other.denominator - other.numerator * self.denominator,
                        self.denominator * other.denominator,
                )

        def __mul__(self, other):
                other = _coerce(other)
                return Fraction(self.numerator * other.numerator, self.denominator * other.denominator)

        def __truediv__(self, other):
                other = _coerce(other)
                if other.numerator == 0:
                        raise ZeroDivisionError("fraction division by zero")
                return Fraction(self.numerator * other.denominator, self.denominator * other.numerator)

        def __eq__(self, other):
                other = _coerce(other)
                return self.numerator == other.numerator and self.denominator == other.denominator

        def __lt__(self, other):
                other = _coerce(other)
                return self.numerator * other.denominator < other.numerator * self.denominator

        def __repr__(self):
                if self.denominator == 1:
                        return str(self.numerator)
                return str(self.numerator) + "/" + str(self.denominator)

        def value(self):
                "قيمة عشرية."
                return self.numerator / self.denominator

        def is_proper(self):
                "هل كسر حقيقي (أصغر من 1)؟"
                return abs(self.numerator) < self.denominator


def _coerce(value):
        "يحوّل عددًا أو كسرًا."
        if isinstance(value, Fraction):
                return value
        return Fraction(value)


def lcm_fraction(a, b):
        "المضاعف المشترك الأصغر لكسرين."
        import math
        a = _coerce(a)
        b = _coerce(b)
        numerator = math.lcm(a.numerator, b.numerator)
        denominator = math.gcd(a.denominator, b.denominator)
        return Fraction(numerator, denominator)


def mixed_number(fraction):
        "يمثل كسرًا كعدد مختلط."
        fraction = _coerce(fraction)
        whole = fraction.numerator // fraction.denominator
        remainder = fraction.numerator % fraction.denominator
        if remainder == 0:
                return str(whole)
        if whole == 0:
                return str(fraction)
        sign = "-" if fraction.numerator < 0 else ""
        return sign + str(abs(whole)) + " و " + str(Fraction(remainder, fraction.denominator))


__all__ = ["Fraction", "lcm_fraction", "mixed_number"]
