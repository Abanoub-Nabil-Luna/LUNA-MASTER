"""اختبارات luna_flashcard_deck — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_flashcard_deck import (
    deck_mastery,
    due_cards,
    next_interval,
    promote,
    review_queue,
)


def test_next_interval():
    assert next_interval(0) == 1
    assert next_interval(2) == 7
    assert next_interval(10) == 30
    try:
        next_interval(-1)
        assert False
    except ValueError:
        pass


def test_promote():
    assert promote(2, True) == 3
    assert promote(2, False) == 0
    assert promote(0, True) == 1


def test_due_cards():
    cards = {"a": 1, "b": 3, "c": 0}
    last_review = {"a": 0, "b": 0, "c": 0}
    assert due_cards(cards, 5, last_review) == ["a", "c"]
    assert due_cards(cards, 30, last_review) == ["a", "b", "c"]
    try:
        due_cards("x", 5, last_review)
        assert False
    except ValueError:
        pass


def test_deck_mastery():
    cards = {"a": 5, "b": 0}
    assert deck_mastery(cards) == 50.0
    try:
        deck_mastery({})
        assert False
    except ValueError:
        pass


def test_review_queue():
    cards = {"a": 0, "b": 0, "c": 0}
    last_review = {"a": 0, "b": 0, "c": 0}
    queue = review_queue(cards, 10, last_review, 2)
    assert queue == ["a", "b"]
    try:
        review_queue(cards, 10, last_review, 0)
        assert False
    except ValueError:
        pass
