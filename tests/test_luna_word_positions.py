"""اختبارات luna_word_positions — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_word_positions import (
    distance_between,
    first_occurrence,
    last_occurrence,
    word_at,
    word_positions,
)


def test_positions():
    positions = word_positions("a b a c")
    assert positions == {"a": [0, 2], "b": [1], "c": [3]}
    assert word_positions("") == {}


def test_occurrences():
    text = "x y x z"
    assert first_occurrence(text, "x") == 0
    assert last_occurrence(text, "x") == 2
    assert first_occurrence(text, "w") is None
    assert last_occurrence(text, "w") is None


def test_word_at():
    assert word_at("a b c", 1) == "b"
    assert word_at("a", 5) is None
    assert word_at("a", -1) is None


def test_distance():
    text = "a b c a"
    assert distance_between(text, "a", "c") == 2
    assert distance_between(text, "c", "a") == 2
    assert distance_between(text, "a", "z") is None
    assert distance_between("a a", "a", "a") == 1
    assert distance_between("a", "a", "a") == 0
