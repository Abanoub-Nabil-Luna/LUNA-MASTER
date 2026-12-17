"""اختبارات luna_next_greater_element — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_next_greater_element import (
    count_visible_pairs,
    next_greater,
    next_greater_circular,
    next_smaller,
    prev_greater,
)


def test_next_greater():
    assert next_greater([4, 5, 2, 25]) == [5, 25, 25, None]
    assert next_greater([3, 3, 3]) == [None, None, None]
    assert next_greater([]) == []
    assert next_greater([7]) == [None]


def test_next_smaller():
    assert next_smaller([4, 5, 2, 25]) == [2, 2, None, None]
    assert next_smaller([1, 2, 3]) == [None, None, None]


def test_prev_greater():
    assert prev_greater([1, 5, 3]) == [None, None, 5]
    assert prev_greater([5, 4, 3]) == [None, 5, 5]


def test_circular():
    assert next_greater_circular([1, 2, 1]) == [2, None, 2]
    assert next_greater_circular([3]) == [None]


def test_visible_pairs():
    assert count_visible_pairs([1, 4, 3]) == 2
    assert count_visible_pairs([]) == 0
    assert count_visible_pairs([5, 4]) == 0
