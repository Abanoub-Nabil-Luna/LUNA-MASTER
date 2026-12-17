"""اختبارات luna_title_case_text — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_title_case_text import (
    capitalize_each,
    sentence_to_title_lines,
    title_case,
    upper_acronyms,
    word_is_title,
)


def test_title_case():
    assert title_case("the quick brown fox") == "The Quick Brown Fox"
    assert title_case("a tale of two cities") == "A Tale of Two Cities"
    assert title_case("") == ""
    assert title_case("hello world") == "Hello World"


def test_custom_minor():
    assert title_case("war and peace", minor_words={"and"}) == "War and Peace"
    assert title_case("the lord of the rings", minor_words=set()) == "The Lord Of The Rings"


def test_capitalize_each():
    assert capitalize_each("hello WORLD") == "Hello World"
    assert capitalize_each("") == ""


def test_acronyms():
    assert upper_acronyms("the fbi and cia", ["fbi", "cia"]) == "the FBI and CIA"
    assert upper_acronyms("nothing", []) == "nothing"


def test_is_title():
    assert word_is_title("Hello") is True
    assert word_is_title("hello") is False
    assert word_is_title("") is False


def test_lines():
    lines = sentence_to_title_lines("one two three four", width=8)
    assert lines[0] == "one two"
    assert all(len(line) <= 8 for line in lines)
