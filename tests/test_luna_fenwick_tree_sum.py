"""اختبارات luna_fenwick_tree_sum — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_fenwick_tree_sum import (
    FenwickTree,
    count_inversions_bit,
    lowbit,
    zeros_tree,
)


def test_prefix():
    tree = FenwickTree([1, 2, 3, 4, 5])
    assert tree.prefix_sum(5) == 15
    assert tree.prefix_sum(3) == 6
    assert tree.prefix_sum(0) == 0


def test_range():
    tree = FenwickTree([1, 2, 3, 4, 5])
    assert tree.range_sum(2, 4) == 9
    assert tree.range_sum(1, 1) == 1


def test_add():
    tree = zeros_tree(3)
    tree.add(1, 10)
    tree.add(3, 5)
    assert tree.prefix_sum(3) == 15
    assert tree.range_sum(1, 2) == 10


def test_errors():
    tree = FenwickTree([1, 2])
    try:
        tree.range_sum(0, 1)
        assert False
    except IndexError:
        pass
    try:
        tree.add(5, 1)
        assert False
    except IndexError:
        pass


def test_lowbit():
    assert lowbit(6) == 2
    assert lowbit(8) == 8
    try:
        lowbit(0)
        assert False
    except ValueError:
        pass


def test_inversions():
    assert count_inversions_bit([3, 1, 2]) == 2
    assert count_inversions_bit([1, 2, 3]) == 0
    assert count_inversions_bit([]) == 0
