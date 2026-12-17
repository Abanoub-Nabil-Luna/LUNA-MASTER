"""اختبارات luna_magic_square — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_magic_square import (
    build_odd_magic_square,
    check_sums,
    doubly_even_magic_square,
    is_magic_square,
    magic_constant,
)


def test_constant():
    assert magic_constant(3) == 15
    assert magic_constant(4) == 34
    assert magic_constant(1) == 1


def test_odd_build():
    square = build_odd_magic_square(3)
    assert is_magic_square(square) is True
    assert is_magic_square(build_odd_magic_square(5)) is True


def test_odd_build_bad():
    try:
        build_odd_magic_square(4)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_doubly_even():
    square = doubly_even_magic_square(4)
    assert is_magic_square(square) is True
    try:
        doubly_even_magic_square(3)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_not_magic():
    assert is_magic_square([[1, 2], [3, 4]]) is False
    assert is_magic_square([]) is False
    assert is_magic_square([[1]]) is True


def test_check_sums():
    sums = check_sums([[1, 2], [3, 4]])
    assert sums["rows"] == [3, 7]
    assert sums["cols"] == [4, 6]
    assert sums["diag1"] == 5
    assert sums["diag2"] == 5
