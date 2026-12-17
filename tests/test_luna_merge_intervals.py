"""اختبارات luna_merge_intervals — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_merge_intervals import (
    contains,
    gaps,
    intersect,
    largest_free_block,
    merge,
    subtract,
    total_coverage,
)


def test_merge_overlapping():
    assert merge([(1, 3), (2, 6), (8, 10)]) == [(1, 6), (8, 10)]


def test_merge_touching():
    assert merge([(1, 2), (3, 4)]) == [(1, 4)]


def test_merge_empty():
    assert merge([]) == []


def test_merge_bad():
    try:
        merge([(5, 1)])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_total_coverage():
    assert total_coverage([(1, 3), (2, 6), (10, 12)]) == 10


def test_intersect():
    assert intersect([(1, 5), (8, 9)], [(3, 8)]) == [(3, 5), (8, 8)]


def test_intersect_disjoint():
    assert intersect([(1, 2)], [(5, 6)]) == []


def test_subtract_middle():
    assert subtract([(1, 10)], (3, 5)) == [(1, 2), (6, 10)]


def test_subtract_edge():
    assert subtract([(1, 10)], (1, 4)) == [(5, 10)]
    assert subtract([(1, 10)], (7, 12)) == [(1, 6)]


def test_gaps():
    assert gaps([(1, 2), (5, 6)]) == [(3, 4)]


def test_gaps_bounds():
    assert gaps([(3, 5)], (0, 10)) == [(0, 2), (6, 10)]
    assert gaps([], (2, 4)) == [(2, 4)]


def test_contains():
    assert contains([(1, 5)], 3) is True
    assert contains([(1, 5)], 6) is False


def test_largest_free_block():
    assert largest_free_block([(1, 2), (7, 8)], (0, 9)) == 4
    assert largest_free_block([(0, 9)], (0, 9)) == 0
