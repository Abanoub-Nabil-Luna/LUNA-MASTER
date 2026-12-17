"""اختبارات luna_tic_tac_toe — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_tic_tac_toe import (
    empty_cells,
    game_state,
    is_full,
    is_valid_board,
    winner_of,
)


def test_winner_rows():
    board = [["X", "X", "X"], ["O", "O", " "], [" ", " ", " "]]
    assert winner_of(board) == "X"


def test_winner_diag():
    board = [["O", "X", "X"], ["X", "O", " "], [" ", " ", "O"]]
    assert winner_of(board) == "O"


def test_no_winner():
    board = [["X", "O", "X"], ["O", "X", "O"], ["O", "X", "O"]]
    assert winner_of(board) is None
    assert is_full(board) is True
    assert game_state(board) == "draw"


def test_state():
    board = [["X", "X", " "], ["O", "O", " "], [" ", " ", " "]]
    assert game_state(board) == "ongoing"
    bad = [["X", "X"], ["O", "O"]]
    assert game_state(bad) == "invalid"


def test_valid_counts():
    assert is_valid_board([["X", "O", " "], [" ", " ", " "], [" ", " ", " "]]) is True
    assert is_valid_board([["X", "X", "O"], [" ", " ", " "], [" ", " ", " "]]) is True
    assert is_valid_board([["X", "X", "X"], [" ", " ", " "], [" ", " ", " "]]) is False
    assert is_valid_board([["A", " ", " "], [" ", " ", " "], [" ", " ", " "]]) is False


def test_empty_cells():
    board = [["X", "O", " "], [" ", " ", " "], [" ", " ", " "]]
    assert len(empty_cells(board)) == 7
    assert empty_cells([["X"] * 3 for _ in range(3)]) == []
