"""luna_complex_ops — أعداد مركبة يدويًا.

جمع وضرب وقطب. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import math


class Complex:
        "عدد مركب بسيط."

        def __init__(self, real, imag=0.0):
                self.real = float(real)
                self.imag = float(imag)

        def __add__(self, other):
                other = _coerce(other)
                return Complex(self.real + other.real, self.imag + other.imag)

        def __sub__(self, other):
                other = _coerce(other)
                return Complex(self.real - other.real, self.imag - other.imag)

        def __mul__(self, other):
                other = _coerce(other)
                return Complex(
                        self.real * other.real - self.imag * other.imag,
                        self.real * other.imag + self.imag * other.real,
                )

        def __truediv__(self, other):
                other = _coerce(other)
                denominator = other.real ** 2 + other.imag ** 2
                if denominator == 0:
                        raise ZeroDivisionError("division by zero complex")
                return Complex(
                        (self.real * other.real + self.imag * other.imag) / denominator,
                        (self.imag * other.real - self.real * other.imag) / denominator,
                )

        def __eq__(self, other):
                other = _coerce(other)
                return self.real == other.real and self.imag == other.imag

        def __repr__(self):
                sign = "+" if self.imag >= 0 else "-"
                return "(" + str(self.real) + " " + sign + " " + str(abs(self.imag)) + "i)"

        def modulus(self):
                "الطول."
                return math.hypot(self.real, self.imag)

        def conjugate(self):
                "المقترن."
                return Complex(self.real, -self.imag)

        def argument(self):
                "الزاوية بالراديان."
                return math.atan2(self.imag, self.real)

        def polar(self):
                "(الطول، الزاوية)."
                return (self.modulus(), self.argument())


def _coerce(value):
        "يحوّل عددًا حقيقيًا."
        if isinstance(value, Complex):
                return value
        return Complex(value)


def from_polar(modulus, angle):
        "يبني مركبًا من قطبي."
        modulus = float(modulus)
        if modulus < 0:
                raise ValueError("negative modulus")
        return Complex(modulus * math.cos(angle), modulus * math.sin(angle))


def power(c, exponent):
        "يرفع لقوة صحيحة بدي موافر."
        c = _coerce(c)
        exponent = int(exponent)
        if exponent < 0:
                raise ValueError("negative exponent unsupported")
        result = Complex(1)
        base = c
        while exponent:
                if exponent & 1:
                        result = result * base
                base = base * base
                exponent >>= 1
        return result


def roots_of_unity(n):
        "جذور الوحدة النونية."
        n = int(n)
        if n <= 0:
                raise ValueError("n must be positive")
        out = []
        for index in range(n):
                angle = 2 * math.pi * index / n
                out.append(Complex(round(math.cos(angle), 10), round(math.sin(angle), 10)))
        return out


__all__ = ["Complex", "from_polar", "power", "roots_of_unity"]
