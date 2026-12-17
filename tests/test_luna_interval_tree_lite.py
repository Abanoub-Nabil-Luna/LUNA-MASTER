"""اختبارات luna_interval_tree_lite — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_interval_tree_lite import (
    IntervalNode,
    IntervalTree,
    contains_point,
    total_covered,
)


def test_insert_query():
    tree = IntervalTree()
    tree.insert(1, 5)
    tree.insert(7, 10)
    tree.insert(4, 8)
    assert tree.query(5, 6) == [(1, 5), (4, 8)]
    assert tree.query(11, 12) == []
    assert tree.query(2, 3) == [(1, 5)]


def test_node_error():
    try:
        IntervalNode(5, 1)
        assert False
    except ValueError:
        pass


def test_contains():
    tree = IntervalTree()
    tree.insert(1, 5)
    assert contains_point(tree, 3) is True
    assert contains_point(tree, 6) is False


def test_covered():
    tree = IntervalTree()
    tree.insert(1, 5)
    tree.insert(4, 8)
    tree.insert(10, 12)
    assert total_covered(tree) == 10


def test_empty():
    tree = IntervalTree()
    assert tree.query(0, 10) == []
    assert total_covered(tree) == 0
