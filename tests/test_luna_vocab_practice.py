"""اختبارات luna_vocab_practice — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_vocab_practice import (
    check_answer,
    drill_plan,
    mastery_pct,
    session_score,
    weak_words,
)


def test_check_answer():
    assert check_answer("cat", "قطة", "قطة") is True
    assert check_answer("cat", "قطة", " قطة ") is True
    assert check_answer("cat", "قطة", "كلب") is False
    try:
        check_answer("", "قطة", "قطة")
        assert False
    except ValueError:
        pass


def test_session_score():
    assert session_score([True, True, False, True]) == 75.0
    assert session_score([True]) == 100.0
    try:
        session_score([])
        assert False
    except ValueError:
        pass


def test_weak_words():
    results = {"a": False, "b": True, "c": False}
    assert weak_words(results) == ["a", "c"]
    assert weak_words({}) == []


def test_mastery_pct():
    results = {"a": True, "b": True, "c": False}
    assert mastery_pct(results) == 66.7
    try:
        mastery_pct({})
        assert False
    except ValueError:
        pass


def test_drill_plan():
    assert drill_plan(["b", "a"], 1) == ["a", "b"]
    assert drill_plan(["a"], 2) == ["a", "a"]
    try:
        drill_plan(["a"], 0)
        assert False
    except ValueError:
        pass
