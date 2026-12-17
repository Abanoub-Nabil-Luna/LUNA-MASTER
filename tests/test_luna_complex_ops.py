"""اختبارات luna_complex_ops — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_complex_ops import (
    Complex,
    from_polar,
    power,
    roots_of_unity,
)


def test_add_sub():
    assert Complex(1, 2) + Complex(3, 4) == Complex(4, 6)
    assert Complex(5, 5) - Complex(2, 3) == Complex(3, 2)


def test_mul():
    assert Complex(1, 2) * Complex(3, 4) == Complex(-5, 10)
    assert Complex(1, 0) * 5 == Complex(5, 0)


def test_div():
    out = Complex(1, 0) / Complex(1, 1)
    assert out.real == 0.5
    assert out.imag == -0.5


def test_div_zero():
    try:
        Complex(1) / Complex(0, 0)
        assert False, "expected ZeroDivisionError"
    except ZeroDivisionError:
        pass


def test_modulus_conjugate():
    assert Complex(3, 4).modulus() == 5.0
    assert Complex(1, 2).conjugate() == Complex(1, -2)


def test_argument():
    assert abs(Complex(1, 1).argument() - 0.7853981633974483) < 1e-12


def test_repr():
    assert repr(Complex(1, 2)) == "(1.0 + 2.0i)"
    assert repr(Complex(1, -2)) == "(1.0 - 2.0i)"


def test_from_polar():
    c = from_polar(2, 0)
    assert c == Complex(2, 0)


def test_power():
    assert power(Complex(0, 1), 2) == Complex(-1, 0)
    assert power(Complex(2), 3) == Complex(8, 0)


def test_roots_of_unity():
    roots = roots_of_unity(4)
    assert len(roots) == 4
    assert abs(roots[0].real - 1.0) < 1e-9
    assert abs(roots[2].real + 1.0) < 1e-9
