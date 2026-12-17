"""اختبارات luna_sentence_reverse — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_sentence_reverse import (
    reverse_each_word,
    reverse_keep_spaces,
    reverse_words_order,
    sentence_case,
    word_positions,
)


def test_reverse_order():
    assert reverse_words_order("the sky is blue") == "blue is sky the"
    assert reverse_words_order("  hello   world  ") == "world hello"
    assert reverse_words_order("") == ""
    assert reverse_words_order("one") == "one"


def test_keep_spaces():
    assert reverse_keep_spaces("a b  c") == "c  b a"
    assert reverse_keep_spaces("x") == "x"


def test_each_word():
    assert reverse_each_word("hello world") == "olleh dlrow"
    assert reverse_each_word("") == ""
    assert reverse_each_word("ab") == "ba"


def test_positions():
    assert word_positions("hello world") == [0, 6]
    assert word_positions("  a  b") == [2, 5]
    assert word_positions("") == []


def test_sentence_case():
    assert sentence_case("hello. world! ok?") == "Hello. World! Ok?"
    assert sentence_case("abc") == "Abc"
