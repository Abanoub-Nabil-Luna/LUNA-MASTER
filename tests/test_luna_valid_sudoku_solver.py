"""اختبارات luna_valid_sudoku_solver — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_valid_sudoku_solver import (
    count_empty,
    first_empty,
    is_valid_board,
    is_valid_placement,
    solve_sudoku,
)


def test_empty_board_valid():
    board = [[0] * 9 for _ in range(9)]
    assert is_valid_board(board) is True
    assert count_empty(board) == 81
    assert first_empty(board) == (0, 0)


def test_valid_placement():
    board = [[0] * 9 for _ in range(9)]
    board[0][0] = 5
    assert is_valid_placement(board, 0, 1, 5) is False
    assert is_valid_placement(board, 1, 1, 5) is False
    assert is_valid_placement(board, 3, 3, 5) is True


def test_conflict_board():
    board = [[0] * 9 for _ in range(9)]
    board[0][0] = 7
    board[0][8] = 7
    assert is_valid_board(board) is False


def test_solve():
    board = [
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
    assert solve_sudoku(board) is True
    assert all(0 not in row for row in board)


def test_bad_shape():
    assert is_valid_board([[0] * 8] * 9) is False
