"""اختبارات luna_majority_vote — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_majority_vote import (
    boyer_moore_vote,
    election_winner,
    majority_two_candidates,
    vote_shares,
)


def test_two_thirds():
    assert majority_two_candidates([3, 2, 3]) == [3]
    assert majority_two_candidates([1, 1, 1, 3, 3, 2, 2, 2]) == [1, 2]
    assert majority_two_candidates([]) == []
    assert majority_two_candidates([1, 2, 3]) == []


def test_general_vote():
    assert boyer_moore_vote([1, 1, 2, 2, 3], 2) == [1, 2]
    assert boyer_moore_vote([5], 1) == [5]


def test_winner():
    assert election_winner(["a", "b", "a"]) == "a"
    assert election_winner(["b", "a"]) == "a"
    assert election_winner([]) is None
    assert election_winner([2, 1, 1]) == 1


def test_shares():
    shares = vote_shares(["a", "a", "b"])
    assert shares["a"] == 66.67
    assert shares["b"] == 33.33
    assert vote_shares([]) == {}
