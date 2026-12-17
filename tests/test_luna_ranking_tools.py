"""اختبارات luna_ranking_tools — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_ranking_tools import (
    dense_ranks,
    leaderboard,
    percentile_ranks,
    rank_of_value,
    standard_ranks,
    top_ranks,
)


def test_dense():
    assert dense_ranks([100, 90, 90, 80]) == [1, 2, 2, 3]
    assert dense_ranks([]) == []


def test_standard():
    assert standard_ranks([100, 90, 90, 80]) == [1, 2, 2, 4]


def test_percentile():
    assert percentile_ranks([10, 20, 30]) == [0.0, 33.33, 66.67]
    assert percentile_ranks([]) == []


def test_top_ranks():
    pairs = top_ranks([50, 70, 60], 2)
    assert pairs == [(70, 1), (60, 2)]


def test_rank_of():
    assert rank_of_value([100, 90, 80], 90) == 2
    assert rank_of_value([100], 50) is None


def test_leaderboard():
    board = leaderboard([("b", 5), ("a", 5), ("c", 9)])
    assert board == [("c", 9), ("a", 5), ("b", 5)]
