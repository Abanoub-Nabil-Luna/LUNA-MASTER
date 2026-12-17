"""اختبارات luna_unique_bst — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_unique_bst import (
    count_bst_with_height,
    num_unique_bst,
    num_unique_bst_range,
    unique_bst_structures,
)


def test_count():
    assert num_unique_bst(0) == 1
    assert num_unique_bst(1) == 1
    assert num_unique_bst(2) == 2
    assert num_unique_bst(3) == 5
    assert num_unique_bst(5) == 42
    assert num_unique_bst(19) == 1767263190


def test_count_bad():
    try:
        num_unique_bst(-1)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_range():
    assert num_unique_bst_range(1, 3) == 5
    assert num_unique_bst_range(2, 2) == 1
    assert num_unique_bst_range(5, 1) == 1


def test_structures():
    structures = unique_bst_structures(3, limit=10)
    assert len(structures) == 5
    assert unique_bst_structures(0, limit=5) == [()]


def test_height():
    assert count_bst_with_height(1, 1) == 1
    assert count_bst_with_height(3, 2) == 10
