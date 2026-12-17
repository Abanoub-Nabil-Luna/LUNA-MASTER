"""اختبارات luna_search_matrix — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_search_matrix import (
    count_smaller_than,
    matrix_max,
    matrix_min,
    search_matrix_flat,
    search_matrix_rows,
)

FLAT = [
    [1, 3, 5],
    [7, 9, 11],
    [13, 15, 17],
]

ROWS = [
    [1, 4, 7],
    [2, 5, 8],
    [3, 6, 9],
]


def test_flat():
    assert search_matrix_flat(FLAT, 9) is True
    assert search_matrix_flat(FLAT, 10) is False
    assert search_matrix_flat([], 1) is False
    assert search_matrix_flat([[5]], 5) is True


def test_rows():
    assert search_matrix_rows(ROWS, 5) is True
    assert search_matrix_rows(ROWS, 10) is False
    assert search_matrix_rows([], 1) is False


def test_extremes():
    assert matrix_max(FLAT) == 17
    assert matrix_min(FLAT) == 1


def test_extremes_bad():
    try:
        matrix_max([])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_count():
    assert count_smaller_than(FLAT, 9) == 4
    assert count_smaller_than(FLAT, 0) == 0
    assert count_smaller_than(FLAT, 100) == 9
