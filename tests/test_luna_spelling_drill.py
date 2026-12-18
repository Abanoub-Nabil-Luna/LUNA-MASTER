"""اختبارات luna_spelling_drill — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_spelling_drill import (
    char_diffs,
    drill_summary,
    hard_words,
    is_correct,
    score_attempts,
)


def test_is_correct():
    assert is_correct("cat", "cat") is True
    assert is_correct("cat", " CAT ") is True
    assert is_correct("cat", "dog") is False
    try:
        is_correct("", "cat")
        assert False
    except ValueError:
        pass


def test_char_diffs():
    assert char_diffs("cat", "cat") == 0
    assert char_diffs("cat", "cot") == 1
    assert char_diffs("cat", "dog") == 3
    try:
        char_diffs("cat", "cats")
        assert False
    except ValueError:
        pass


def test_score_attempts():
    assert score_attempts("cat", ["cat", "cat", "dog"]) == 66.7
    assert score_attempts("cat", ["cat"]) == 100.0
    try:
        score_attempts("cat", [])
        assert False
    except ValueError:
        pass


def test_hard_words():
    results = {"a": 30, "b": 80, "c": 49, "d": 50}
    assert hard_words(results) == ["a", "c"]


def test_drill_summary():
    results = {"a": 30, "b": 80}
    summary = drill_summary(results)
    assert summary == {"words": 2, "average": 55.0, "hard": 1}
    try:
        drill_summary({})
        assert False
    except ValueError:
        pass
