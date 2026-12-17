"""luna_continued_fraction — متفاصلات عادية.

عشري إلى متفاصلة والعكس. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def decimal_to_fraction(value, max_denominator=1000000):
        "يعيد (بسط، مقام) بتقريب عقلاني."
        value = float(value)
        if value != value or value in (float("inf"), float("-inf")):
                raise ValueError("value must be finite")
        sign = -1 if value < 0 else 1
        value = abs(value)
        best_num, best_den = 0, 1
        low_num, low_den = 0, 1
        high_num, high_den = 1, 0
        while True:
                num = low_num + high_num
                den = low_den + high_den
                if den > int(max_denominator):
                        break
                approx = num / den
                if abs(approx - value) < abs(best_num / best_den - value):
                        best_num, best_den = num, den
                if approx < value:
                        low_num, low_den = num, den
                elif approx > value:
                        high_num, high_den = num, den
                else:
                        break
        return sign * best_num, best_den


def fraction_to_continued(numerator, denominator):
        "يحوّل كسرًا إلى متفاصلة."
        numerator = int(numerator)
        denominator = int(denominator)
        if denominator == 0:
                raise ValueError("zero denominator")
        if denominator < 0:
                numerator, denominator = -numerator, -denominator
        terms = []
        while denominator:
                quotient = numerator // denominator
                terms.append(quotient)
                numerator, denominator = denominator, numerator - quotient * denominator
        return terms


def continued_to_fraction(terms):
        "متفاصلة إلى كسر مبسط."
        terms = [int(t) for t in terms]
        if not terms:
                raise ValueError("empty terms")
        numerator = terms[-1]
        denominator = 1
        for term in reversed(terms[:-1]):
                numerator, denominator = term * numerator + denominator, numerator
        return numerator, denominator


def simplify_fraction(numerator, denominator):
        "يبسط كسرًا."
        import math
        numerator = int(numerator)
        denominator = int(denominator)
        if denominator == 0:
                raise ValueError("zero denominator")
        divisor = math.gcd(abs(numerator), abs(denominator))
        if denominator < 0:
                divisor = -divisor
        return numerator // divisor, denominator // divisor


def fraction_value(numerator, denominator, digits=6):
        "قيمة عشرية مقررة."
        numerator, denominator = simplify_fraction(numerator, denominator)
        return round(numerator / denominator, int(digits))


def convergents_of(numerator, denominator, count):
        "أول count مقاربات."
        terms = fraction_to_continued(numerator, denominator)
        out = []
        for depth in range(1, min(int(count), len(terms)) + 1):
                num, den = 1, 0
                for term in reversed(terms[:depth]):
                        num, den = term * num + den, num
                out.append((num, den))
        return out


__all__ = [
        "decimal_to_fraction", "fraction_to_continued",
        "continued_to_fraction", "simplify_fraction",
        "fraction_value", "convergents_of",
]
