"""اختبارات luna_pascal_triangle — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_pascal_triangle import (
    binomial,
    binomial_coefficients,
    lattice_paths,
    pascal_row,
    pascal_triangle,
)


def test_row():
    assert pascal_row(0) == [1]
    assert pascal_row(1) == [1, 1]
    assert pascal_row(4) == [1, 4, 6, 4, 1]
    assert pascal_row(6) == [1, 6, 15, 20, 15, 6, 1]


def test_triangle():
    triangle = pascal_triangle(4)
    assert triangle == [[1], [1, 1], [1, 2, 1], [1, 3, 3, 1]]
    assert pascal_triangle(0) == []


def test_binomial():
    assert binomial(5, 2) == 10
    assert binomial(0, 0) == 1
    assert binomial(3, 5) == 0
    assert binomial(10, 0) == 1


def test_coefficients():
    assert binomial_coefficients(2) == [1, 2, 1]
    assert binomial_coefficients(3) == [1, 3, 3, 1]


def test_lattice():
    assert lattice_paths(2, 2) == 6
    assert lattice_paths(0, 0) == 1
    assert lattice_paths(3, 1) == 4


def test_bad():
    try:
        pascal_row(-1)
        assert False, "expected ValueError"
    except ValueError:
        pass
