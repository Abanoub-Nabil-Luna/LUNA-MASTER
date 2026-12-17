"""اختبارات luna_fenwick_tree — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_fenwick_tree import (
    FenwickTree,
    inversion_count_fenwick,
    kth_prefix,
)


def test_prefix_sums():
    tree = FenwickTree([1, 3, 5, 7, 9])
    assert tree.prefix_sum(5) == 25
    assert tree.prefix_sum(2) == 4
    assert tree.prefix_sum(0) == 0


def test_range_sum():
    tree = FenwickTree([1, 3, 5, 7, 9])
    assert tree.range_sum(1, 3) == 15
    assert tree.range_sum(0, 4) == 25


def test_update():
    tree = FenwickTree([1, 3, 5])
    tree.add(1, 10)
    assert tree.range_sum(0, 2) == 19
    assert tree.total() == 19


def test_update_bad():
    tree = FenwickTree([1])
    try:
        tree.add(5, 1)
        assert False, "expected IndexError"
    except IndexError:
        pass


def test_bad_range():
    tree = FenwickTree([1, 2])
    try:
        tree.range_sum(1, 0)
        assert False, "expected IndexError"
    except IndexError:
        pass


def test_inversions():
    assert inversion_count_fenwick([2, 1]) == 1
    assert inversion_count_fenwick([3, 2, 1]) == 3
    assert inversion_count_fenwick([1, 2, 3]) == 0


def test_kth_prefix():
    tree = FenwickTree([1, 0, 2, 0])
    assert kth_prefix(tree, 1) == 0
    assert kth_prefix(tree, 2) == 2
    assert kth_prefix(tree, 99) is None
