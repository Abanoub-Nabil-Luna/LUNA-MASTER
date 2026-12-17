"""اختبارات luna_catalan_number — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_catalan_number import (
    catalan,
    catalan_mod,
    catalan_sequence,
    count_binary_trees,
    count_paths_diagonal,
    count_valid_parentheses,
)


def test_catalan():
    assert catalan(0) == 1
    assert catalan(1) == 1
    assert catalan(3) == 5
    assert catalan(5) == 42
    assert catalan(10) == 16796


def test_sequence():
    assert catalan_sequence(6) == [1, 1, 2, 5, 14, 42]
    assert catalan_sequence(0) == []


def test_named():
    assert count_valid_parentheses(3) == 5
    assert count_binary_trees(4) == 14
    assert count_paths_diagonal(4) == 14


def test_mod():
    assert catalan_mod(5, 100) == 42
    assert catalan_mod(10, 7) == 16796 % 7


def test_bad():
    try:
        catalan(-1)
        assert False, "expected ValueError"
    except ValueError:
        pass
    try:
        catalan_mod(3, 0)
        assert False, "expected ValueError"
    except ValueError:
        pass
