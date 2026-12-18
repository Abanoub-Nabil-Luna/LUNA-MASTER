"""luna_retro_board — لوحة الاستخلاص.

إدارة بنود الاستخلاص السريع. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

COLUMNS = ["went_well", "to_improve", "actions"]


def add_item(board, column, item):
        "إضافة بند للوحة."
        if not isinstance(board, dict):
                raise ValueError("board must be dict")
        if column not in COLUMNS:
                raise ValueError("unknown column")
        if not item:
                raise ValueError("item required")
        board.setdefault(column, []).append(item)
        return board[column]


def vote(board, column, item, votes):
        "تصويت لبند."
        if column not in COLUMNS:
                raise ValueError("unknown column")
        items = board.get(column, [])
        if item not in items:
                raise KeyError("item not in column")
        votes[item] = votes.get(item, 0) + 1
        return votes[item]


def top_actions(board, votes, n=3):
        "أهم الإجراءات."
        n = int(n)
        if n <= 0:
                raise ValueError("n must be positive")
        actions = board.get("actions", [])
        ranked = sorted(actions, key=lambda a: (-votes.get(a, 0), a))
        return ranked[:n]


def board_stats(board):
        "إحصاءات اللوحة."
        if not isinstance(board, dict):
                raise ValueError("board must be dict")
        return {column: len(board.get(column, [])) for column in COLUMNS}


def carry_over(board, done_actions):
        "الإجراءات غير المنفذة."
        if not isinstance(done_actions, list):
                raise ValueError("done_actions must be a list")
        return [a for a in board.get("actions", []) if a not in done_actions]


__all__ = [
    "COLUMNS", "add_item", "vote",
    "top_actions", "board_stats", "carry_over",
]
