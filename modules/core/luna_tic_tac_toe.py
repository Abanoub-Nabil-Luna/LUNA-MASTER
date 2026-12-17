"""luna_tic_tac_toe — إكس أو.

فحص حالة الرقعة والفائز. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def winner_of(board):
        "يعيد X أو O أو None حسب الفائز."
        if len(board) != 3 or any(len(row) != 3 for row in board):
                raise ValueError("board must be 3x3")
        lines = []
        lines.extend(board)
        lines.extend([[board[r][c] for r in range(3)] for c in range(3)])
        lines.append([board[i][i] for i in range(3)])
        lines.append([board[i][2 - i] for i in range(3)])
        for line in lines:
                if line[0] != " " and line[0] == line[1] == line[2]:
                        return line[0]
        return None


def is_full(board):
        "هل الرقعة ممتلئة؟"
        return all(cell != " " for row in board for cell in row)


def is_valid_board(board):
        "هل عدد X وO منطقي؟"
        if len(board) != 3 or any(len(row) != 3 for row in board):
                raise ValueError("board must be 3x3")
        flat = [cell for row in board for cell in row]
        if any(cell not in ("X", "O", " ") for cell in flat):
                return False
        x_count = flat.count("X")
        o_count = flat.count("O")
        return x_count == o_count or x_count == o_count + 1


def game_state(board):
        "حالة اللعبة: X/O فاز، تعادل، جارية، أو غير صالحة."
        if not is_valid_board(board):
                return "invalid"
        winner = winner_of(board)
        if winner:
                return "win_" + winner
        if is_full(board):
                return "draw"
        return "ongoing"


def empty_cells(board):
        "مواضع الخلايا الفارغة."
        return [(r, c) for r in range(3) for c in range(3) if board[r][c] == " "]


__all__ = [
        "winner_of", "is_full", "is_valid_board", "game_state", "empty_cells",
]
