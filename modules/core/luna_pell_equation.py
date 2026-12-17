"""luna_pell_equation — معادلة بِل x² − Dy² = 1.

حل أولي بالتقريب المستمر. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import math


def continued_fraction_sqrt(d, terms=32):
        "متفاصلة √d كقائمة [a0, a1, ...]."
        d = int(d)
        if d <= 0:
                raise ValueError("d must be positive")
        root = math.isqrt(d)
        if root * root == d:
                raise ValueError("d is a perfect square")
        a0 = root
        m = 0
        den = 1
        out = [a0]
        for _ in range(max(1, int(terms))):
                m = den * a0 - m
                den = (d - m * m) // den
                a0 = (root + m) // den
                out.append(a0)
        return out


def convergent(fraction_terms, depth):
        "المقارب رقم depth من متفاصلة."
        fraction_terms = list(fraction_terms)
        depth = int(depth)
        if depth < 1 or depth > len(fraction_terms):
                raise ValueError("depth out of range")
        numerator = fraction_terms[0]
        denominator = 1
        for term in fraction_terms[1:depth]:
                numerator, denominator = term * numerator + denominator, numerator
        return numerator, denominator


def solve_pell(d):
        "أصغر حل لمعادلة بِل."
        d = int(d)
        if d <= 0:
                raise ValueError("d must be positive")
        if math.isqrt(d) ** 2 == d:
                raise ValueError("d must not be a perfect square")
        terms = continued_fraction_sqrt(d, 64)
        for depth in range(1, len(terms) + 1):
                x, y = convergent(terms, depth)
                if x * x - d * y * y == 1:
                        return x, y
        raise ValueError("no solution found within terms")


def pell_check(x, y, d):
        "يتحقق من حل معادلة بِل."
        return int(x) ** 2 - int(d) * int(y) ** 2 == 1


def pell_values_table(d, count):
        "أول count حلول بتكبير القوة."
        x, y = solve_pell(d)
        out = [(x, y)]
        base_x, base_y = x, y
        for _ in range(1, max(1, int(count))):
                x, y = (
                        base_x * x + int(d) * base_y * y,
                        base_x * y + base_y * x,
                )
                out.append((x, y))
        return out


__all__ = ["continued_fraction_sqrt", "convergent", "solve_pell", "pell_check", "pell_values_table"]
