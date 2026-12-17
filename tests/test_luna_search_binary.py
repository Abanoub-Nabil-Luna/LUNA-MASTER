"""اختبارات luna_search_binary — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_search_binary import (
    binary_search,
    binary_search_descending,
    closest_value,
    contains,
    count_occurrences,
    find_first,
    find_last,
    insertion_point,
    lower_bound,
    range_slice,
    rotated_search,
    upper_bound,
)


DATA = [1, 3, 3, 5, 7, 9, 9, 9, 12]


def test_binary_search_found():
    assert binary_search(DATA, 5) == 3
    assert binary_search(DATA, 1) == 0
    assert binary_search(DATA, 12) == 8


def test_binary_search_missing():
    assert binary_search(DATA, 4) is None
    assert binary_search([], 1) is None
    assert binary_search(DATA, 0) is None


def test_bounds():
    assert lower_bound(DATA, 9) == 5
    assert upper_bound(DATA, 9) == 8
    assert lower_bound(DATA, 4) == 3
    assert upper_bound(DATA, 4) == 3


def test_find_first_last():
    assert find_first(DATA, 3) == 1
    assert find_last(DATA, 3) == 2
    assert find_first(DATA, 9) == 5
    assert find_last(DATA, 9) == 7
    assert find_first(DATA, 4) is None


def test_count_occurrences():
    assert count_occurrences(DATA, 9) == 3
    assert count_occurrences(DATA, 3) == 2
    assert count_occurrences(DATA, 4) == 0


def test_contains():
    assert contains(DATA, 7) is True
    assert contains(DATA, 8) is False


def test_closest_value():
    assert closest_value(DATA, 6) == 5
    assert closest_value(DATA, 6.6) == 7
    assert closest_value(DATA, 0) == 1
    assert closest_value(DATA, 100) == 12


def test_closest_empty():
    try:
        closest_value([], 1)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_insertion_point():
    assert insertion_point(DATA, 4) == 3
    assert insertion_point(DATA, 0) == 0


def test_range_slice():
    assert range_slice(DATA, 3, 9) == [3, 3, 5, 7]
    assert range_slice(DATA, 10, 20) == [12]


def test_rotated_search():
    rotated = [6, 7, 8, 1, 2, 3, 4]
    assert rotated_search(rotated, 2) == 4
    assert rotated_search(rotated, 7) == 1
    assert rotated_search(rotated, 5) is None
    assert rotated_search([1], 1) == 0


def test_descending_search():
    desc = [12, 9, 7, 5, 3, 1]
    assert binary_search_descending(desc, 7) == 2
    assert binary_search_descending(desc, 4) is None
