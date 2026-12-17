"""luna_valid_sudoku_solver — فحص وحل سودوكو.

تحقق وحل لوح 9×9. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

EMPTY = 0


def _cells():
        return [(r, c) for r in range(9) for c in range(9)]


def is_valid_placement(board, row, col, value):
        "هل يمكن وضع value في (row, col)؟"
        value = int(value)
        for c in range(9):
                if c != col and board[row][c] == value:
                        return False
        for r in range(9):
                if r != row and board[r][col] == value:
                        return False
        br, bc = (row // 3) * 3, (col // 3) * 3
        for r in range(br, br + 3):
                for c in range(bc, bc + 3):
                        if (r, c) != (row, col) and board[r][c] == value:
                                return False
        return True


def is_valid_board(board):
        "هل اللوح الحالي سليم (بلا تعارض)؟"
        if len(board) != 9 or any(len(row) != 9 for row in board):
                return False
        for row in range(9):
                for col in range(9):
                        value = board[row][col]
                        if value == EMPTY:
                                continue
                        if not 1 <= value <= 9:
                                return False
                        if not is_valid_placement(board, row, col, value):
                                return False
        return True


def solve_sudoku(board):
        "يحل اللوح في مكانه؛ يعيد True إن حُلّ."
        if not is_valid_board(board):
                return False
        for row, col in _cells():
                if board[row][col] == EMPTY:
                        for value in range(1, 10):
                                if is_valid_placement(board, row, col, value):
                                        board[row][col] = value
                                        if solve_sudoku(board):
                                                return True
                                        board[row][col] = EMPTY
                        return False
        return True


def count_empty(board):
        "عدد الخلايا الفارغة."
        return sum(1 for row, col in _cells() if board[row][col] == EMPTY)


def first_empty(board):
        "أول خلية فارغة أو None."
        for row, col in _cells():
                if board[row][col] == EMPTY:
                        return row, col
        return None


__all__ = [
        "solve_sudoku", "is_valid_board", "is_valid_placement",
        "count_empty", "first_empty", "EMPTY",
]
