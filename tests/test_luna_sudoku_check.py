"""اختبارات luna_sudoku_check — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_sudoku_check import (
    candidates_for,
    find_empty,
    is_solved,
    is_valid_board,
)

VALID = [
    [5, 3, 0, 0, 7, 0, 0, 0, 0],
    [6, 0, 0, 1, 9, 5, 0, 0, 0],
    [0, 9, 8, 0, 0, 0, 0, 6, 0],
    [8, 0, 0, 0, 6, 0, 0, 0, 3],
    [4, 0, 0, 8, 0, 3, 0, 0, 1],
    [7, 0, 0, 0, 2, 0, 0, 0, 6],
    [0, 6, 0, 0, 0, 0, 2, 8, 0],
    [0, 0, 0, 4, 1, 9, 0, 0, 5],
    [0, 0, 0, 0, 8, 0, 0, 7, 9],
]


def test_valid_partial():
    assert is_valid_board(VALID) is True


def test_valid_solved():
    solved = [
        [5, 3, 4, 6, 7, 8, 9, 1, 2],
        [6, 7, 2, 1, 9, 5, 3, 4, 8],
        [1, 9, 8, 3, 4, 2, 5, 6, 7],
        [8, 5, 9, 7, 6, 1, 4, 2, 3],
        [4, 2, 6, 8, 5, 3, 7, 9, 1],
        [7, 1, 3, 9, 2, 4, 8, 5, 6],
        [9, 6, 1, 5, 3, 7, 2, 8, 4],
        [2, 8, 7, 4, 1, 9, 6, 3, 5],
        [3, 4, 5, 2, 8, 6, 1, 7, 9],
    ]
    assert is_solved(solved) is True
    assert is_solved(VALID) is False


def test_invalid_row():
    bad = [row[:] for row in VALID]
    bad[0][0] = 5
    bad[0][2] = 5
    assert is_valid_board(bad) is False


def test_invalid_col():
    bad = [row[:] for row in VALID]
    bad[0][0] = 6
    assert is_valid_board(bad) is False


def test_bad_shape():
    try:
        is_valid_board([[1]])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_find_empty():
    assert find_empty(VALID) == (0, 2)
    full = [[1] * 9 for _ in range(9)]
    assert find_empty(full) is None


def test_candidates():
    candidates = candidates_for(VALID, 0, 2)
    assert 1 not in candidates
    assert all(c in (1, 2, 3, 4) for c in candidates)
