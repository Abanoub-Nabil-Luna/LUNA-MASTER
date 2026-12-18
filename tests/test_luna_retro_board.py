"""اختبارات luna_retro_board — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_retro_board import (
    add_item,
    board_stats,
    carry_over,
    top_actions,
    vote,
)


def test_add_item():
    board = {}
    add_item(board, "went_well", "tests pass")
    assert board["went_well"] == ["tests pass"]
    try:
        add_item(board, "invalid", "x")
        assert False
    except ValueError:
        pass
    try:
        add_item(board, "actions", "")
        assert False
    except ValueError:
        pass


def test_vote():
    board = {"actions": ["write docs"]}
    votes = {}
    assert vote(board, "actions", "write docs", votes) == 1
    assert vote(board, "actions", "write docs", votes) == 2
    try:
        vote(board, "actions", "missing", votes)
        assert False
    except KeyError:
        pass


def test_top_actions():
    board = {"actions": ["a", "b", "c"]}
    votes = {"b": 5, "a": 3, "c": 3}
    assert top_actions(board, votes) == ["b", "a", "c"]
    assert top_actions(board, votes, 1) == ["b"]


def test_board_stats():
    board = {"went_well": ["x"], "to_improve": ["y", "z"]}
    stats = board_stats(board)
    assert stats == {"went_well": 1, "to_improve": 2, "actions": 0}


def test_carry_over():
    board = {"actions": ["a", "b"]}
    assert carry_over(board, ["a"]) == ["b"]
    assert carry_over(board, ["a", "b"]) == []
