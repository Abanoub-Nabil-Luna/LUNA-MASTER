"""اختبارات luna_line_wrap — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_line_wrap import (
    fill,
    justify_line,
    line_lengths,
    truncate_lines,
    wrap_chars,
    wrap_list,
    wrap_words,
)


def test_wrap_words():
    out = wrap_words("the quick brown fox", 10)
    assert out == "the quick\nbrown fox"


def test_wrap_words_empty():
    assert wrap_words("", 5) == ""


def test_wrap_keeps_paragraphs():
    out = wrap_words("a b\nc", 3)
    assert out == "a b\nc"


def test_wrap_chars():
    assert wrap_chars("abcdef", 2) == "ab\ncd\nef"


def test_wrap_chars_bad():
    try:
        wrap_chars("a", 0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_wrap_list():
    assert wrap_list("aa bb cc", 5) == ["aa bb", "cc"]


def test_fill():
    assert fill("one two three", 7) == "one two\nthree"


def test_truncate_lines():
    assert truncate_lines("1\n2\n3", 2) == "1\n2…"
    assert truncate_lines("1\n2", 5) == "1\n2"


def test_truncate_bad():
    try:
        truncate_lines("x", 0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_line_lengths():
    assert line_lengths("ab\nc") == [2, 1]


def test_justify_line():
    out = justify_line("aa bb", 6)
    assert out == "aa   bb"
    assert justify_line("one", 5) == "one  "


def test_justify_bad():
    try:
        justify_line("a", 0)
        assert False, "expected ValueError"
    except ValueError:
        pass
