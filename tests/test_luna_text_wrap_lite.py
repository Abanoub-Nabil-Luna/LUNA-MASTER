"""اختبارات luna_text_wrap_lite — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_text_wrap_lite import (
    count_wrapped_lines,
    justify_line,
    longest_word,
    wrap_text,
    wrap_to_string,
)


def test_wrap():
    lines = wrap_text("the quick brown fox", 10)
    assert lines == ["the quick", "brown fox"]
    assert wrap_text("", 5) == []


def test_wrap_long_word():
    lines = wrap_text("abcdefghij", 4)
    assert lines == ["abcd", "efgh", "ij"]


def test_wrap_errors():
    try:
        wrap_text("x", 0)
        assert False
    except ValueError:
        pass


def test_wrap_string():
    text = wrap_to_string("a b c", 3)
    assert text == "a b\nc"


def test_longest_word():
    assert longest_word("hi there world") == "there"
    assert longest_word("") == ""


def test_justify():
    assert justify_line(["a", "b", "c"], 5) == "a  b c"
    assert justify_line(["solo"], 5) == "solo"
    assert justify_line([], 5) == ""
    assert count_wrapped_lines("a b c d", 3) == 3
