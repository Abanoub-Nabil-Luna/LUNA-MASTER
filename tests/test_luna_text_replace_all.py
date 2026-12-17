"""اختبارات luna_text_replace_all — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_text_replace_all import (
    replace_all,
    replace_case_insensitive,
    replace_count,
    replace_once,
    strip_chars,
)


def test_replace_all():
    assert replace_all("a-b-c", [("-", "+")]) == "a+b+c"
    out = replace_all("ab", [("a", "b"), ("b", "c")])
    assert out == "cc"


def test_replace_errors():
    try:
        replace_all("x", [("", "y")])
        assert False
    except ValueError:
        pass


def test_replace_count():
    text, count = replace_count("aaa", "a", "b")
    assert (text, count) == ("bbb", 3)
    text, count = replace_count("xyz", "q", "b")
    assert (text, count) == ("xyz", 0)


def test_replace_once():
    assert replace_once("aaa", "a", "b") == "baa"


def test_case_insensitive():
    assert replace_case_insensitive("Cat CAT cat", "cat", "dog") == "dog dog dog"


def test_strip_chars():
    assert strip_chars("xxhelloxx", "x") == "hello"
    assert strip_chars("  hi  ", " ") == "hi"

