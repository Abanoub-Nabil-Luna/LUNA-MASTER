"""اختبارات luna_phone_letters — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_phone_letters import (
    digit_frequency_in_number,
    letters_for_digit,
    number_to_candidate_words,
    vanity_options,
    word_matches_number,
)


def test_letters():
    assert letters_for_digit("2") == "ABC"
    assert letters_for_digit("7") == "PQRS"
    assert len(letters_for_digit("9")) == 4


def test_letters_bad():
    try:
        letters_for_digit("1")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_matches():
    assert word_matches_number("ADG", "234") is True
    assert word_matches_number("ABG", "234") is False
    assert word_matches_number("ABC", "23") is False


def test_candidates():
    words = number_to_candidate_words("23", ["AD", "BE", "XYZ"])
    assert sorted(words) == ["AD", "BE"]
    assert number_to_candidate_words("23", []) == []


def test_frequency():
    assert digit_frequency_in_number("222") == {"2": 3}
    assert digit_frequency_in_number("12") == {"2": 1}
    assert digit_frequency_in_number("") == {}


def test_vanity():
    options = vanity_options("23")
    assert len(options) == 9
    assert "AD" in options and "CF" in options
    assert vanity_options("1") == []
    assert vanity_options("") == []
