"""اختبارات luna_longest_common_subsequence — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_longest_common_subsequence import (
    edit_distance_via_lcs,
    lcs_length,
    lcs_of_many,
    lcs_string,
    shortest_common_supersequence,
)


def test_length():
    assert lcs_length("abcde", "ace") == 3
    assert lcs_length("abc", "abc") == 3
    assert lcs_length("abc", "def") == 0
    assert lcs_length("", "abc") == 0


def test_string():
    assert lcs_string("abcde", "ace") == "ace"
    assert lcs_string("AGGTAB", "GXTXAYB") == "GTAB"
    assert lcs_string("", "abc") == ""


def test_supersequence():
    assert len(shortest_common_supersequence("abac", "cab")) == 5
    assert shortest_common_supersequence("", "abc") == "abc"


def test_many():
    assert lcs_of_many(["abcd", "acbd", "acd"]) == "ad"
    assert lcs_of_many([]) == ""
    assert lcs_of_many(["xyz"]) == "xyz"


def test_edit_distance():
    assert edit_distance_via_lcs("sea", "eat") == 4
    assert edit_distance_via_lcs("abc", "abc") == 0
