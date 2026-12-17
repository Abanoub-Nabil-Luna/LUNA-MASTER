"""اختبارات luna_segment_tree_sum — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_segment_tree_sum import (
    SegmentTree,
    apply_range_add,
    build_from_diff,
    range_sum_bruteforce,
)


def test_query():
    tree = SegmentTree([1, 3, 5, 7, 9])
    assert tree.query(0, 4) == 25
    assert tree.query(1, 3) == 15
    assert tree.query(2, 2) == 5


def test_update():
    tree = SegmentTree([1, 3, 5])
    tree.update(1, 10)
    assert tree.query(0, 2) == 16
    assert tree.query(1, 1) == 10


def test_errors():
    tree = SegmentTree([1, 2])
    try:
        tree.query(0, 5)
        assert False
    except IndexError:
        pass
    try:
        tree.update(9, 1)
        assert False
    except IndexError:
        pass
    empty = SegmentTree([])
    try:
        empty.query(0, 0)
        assert False
    except IndexError:
        pass


def test_bruteforce():
    assert range_sum_bruteforce([1, 2, 3], 0, 1) == 3


def test_diff():
    diff = build_from_diff([1, 3, 6])
    assert diff == [1, 2, 3]
    diff = apply_range_add(diff, 0, 1, 10)
    values = []
    current = 0
    for d in diff:
        current += d
        values.append(current)
    assert values == [11, 13, 6]
