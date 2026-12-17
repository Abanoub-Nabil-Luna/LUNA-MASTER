"""luna_sudoku_check — فحص سودوكو.

تحقق من صفوف وأعمدة ومربعات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def _cells_ok(values):
        "فحص تسعة خلايا: 1..9 بلا تكرار مع السماح بالأصفار."
        present = [v for v in values if v != 0]
        return len(present) == len(set(present)) and all(1 <= v <= 9 for v in present)


def is_valid_board(board):
        "هل اللوحة 9×9 صالحة (الأصفار فراغات)؟"
        if len(board) != 9 or any(len(row) != 9 for row in board):
                raise ValueError("board must be 9x9")
        board = [[int(v) for v in row] for row in board]
        for row in board:
                if not _cells_ok(row):
                        return False
        for col in range(9):
                if not _cells_ok([board[row][col] for row in range(9)]):
                        return False
        for box_row in range(0, 9, 3):
                for box_col in range(0, 9, 3):
                        cells = [board[r][c]
                                 for r in range(box_row, box_row + 3)
                                 for c in range(box_col, box_col + 3)]
                        if not _cells_ok(cells):
                                return False
        return True


def is_solved(board):
        "هل اللوحة محلولة بالكامل؟"
        board = [[int(v) for v in row] for row in board]
        if any(0 in row for row in board):
                return False
        return is_valid_board(board)


def find_empty(board):
        "أول خلية فارغة أو None."
        board = [[int(v) for v in row] for row in board]
        for r in range(9):
                for c in range(9):
                        if board[r][c] == 0:
                                return (r, c)
        return None


def candidates_for(board, row, col):
        "القيم الممكنة لخلية فارغة."
        board = [[int(v) for v in row] for row in board]
        if not (0 <= row < 9 and 0 <= col < 9):
                raise IndexError("bad cell")
        used = set()
        for c in range(9):
                used.add(board[row][c])
        for r in range(9):
                used.add(board[r][col])
        br = (row // 3) * 3
        bc = (col // 3) * 3
        for r in range(br, br + 3):
                for c in range(bc, bc + 3):
                        used.add(board[r][c])
        return sorted(value for value in range(1, 10) if value not in used)


__all__ = [
        "is_valid_board", "is_solved", "find_empty", "candidates_for",
]
