"""اختبارات luna_longest_word — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_longest_word import (
    avg_length,
    length_histogram,
    length_spread,
    longer_than,
    longest_word,
    median_length,
    shortest_word,
    top_longest,
    top_shortest,
    words_of_length,
)


DOC = "كتاب قلم مصباح كتابات مصباح"


def test_longest():
    assert longest_word(DOC) == "كتابات"
    assert longest_word("") == ""


def test_shortest():
    assert shortest_word(DOC) == "قلم"
    assert shortest_word("") == ""


def test_top_longest():
    assert top_longest(DOC, 2) == ["كتابات", "مصباح"]


def test_top_shortest():
    out = top_shortest(DOC, 2)
    assert out[0] == "قلم"


def test_words_of_length():
    assert words_of_length(DOC, 4) == ["قلم"]
    assert words_of_length(DOC, 99) == []


def test_length_histogram():
    hist = length_histogram(DOC)
    assert hist[3] == 1
    assert hist[6] == 2
    assert hist[5] == 2


def test_length_spread():
    assert length_spread(DOC) == 3
    assert length_spread("") == 0


def test_longer_than():
    out = longer_than(DOC, 4)
    assert "كتابات" in out
    assert "قلم" not in out


def test_avg_length():
    assert avg_length("abc de") == 2.5
    assert avg_length("") == 0.0


def test_median_length():
    assert median_length("ab cde") == 2.5
    assert median_length("a bb ccc") == 2.0
    assert median_length("") == 0.0
