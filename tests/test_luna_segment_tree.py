"""اختبارات luna_segment_tree — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_segment_tree import (
    SegmentTree,
    build_sum_tree,
    range_max_naive,
)


def test_build_and_query():
    tree = SegmentTree([1, 3, 5, 7, 9, 11])
    assert tree.range_sum(0, 5) == 36
    assert tree.range_sum(1, 3) == 15
    assert tree.range_sum(4, 4) == 9


def test_update():
    tree = SegmentTree([1, 3, 5, 7])
    tree.update(1, 10)
    assert tree.range_sum(0, 2) == 16
    assert tree.range_sum(1, 1) == 10


def test_update_bad_index():
    tree = SegmentTree([1, 2])
    try:
        tree.update(5, 1)
        assert False, "expected IndexError"
    except IndexError:
        pass


def test_query_bad_range():
    tree = SegmentTree([1, 2, 3])
    try:
        tree.range_sum(2, 1)
        assert False, "expected IndexError"
    except IndexError:
        pass


def test_single_element():
    tree = build_sum_tree([42])
    assert tree.range_sum(0, 0) == 42


def test_empty_tree():
    try:
        SegmentTree([])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_naive_max():
    assert range_max_naive([1, 9, 3], 0, 2) == 9
