"""اختبارات luna_replace_many — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_replace_many import (
        count_replacements,
        normalize_arabic_digits,
        replace_map,
        replace_many,
        replace_once_each,
        strip_chars_set,
        to_arabic_digits,
        translate_letters,
)


def test_replace_many():
        assert replace_many("aXbXc", [("X", "-")]) == "a-b-c"
        assert replace_many("ab", [("a", "b"), ("b", "a")]) == "ba"


def test_replace_map():
        assert replace_map("hi", {"h": "H"}) == "Hi"


def test_normalize_arabic_digits():
        assert normalize_arabic_digits("\u0661\u0662\u0663") == "123"


def test_to_arabic_digits():
        assert to_arabic_digits("123") == "\u0661\u0662\u0663"


def test_strip_chars_set():
        assert strip_chars_set("a-b-c", "-") == "abc"
        assert strip_chars_set("a b", " ") == "ab"


def test_translate_letters():
        assert translate_letters("abc", "abc", "xyz") == "xyz"
        assert translate_letters("aX", "a", "b") == "bX"


def test_translate_bad():
        try:
                translate_letters("a", "ab", "x")
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_replace_once_each():
        assert replace_once_each("aaa", [("a", "b")]) == "baa"
        assert replace_once_each("abab", [("a", "x"), ("b", "y")]) == "xyab"


def test_count_replacements():
        assert count_replacements("aXbX", [("X", "-")]) == [2]
        assert count_replacements("abc", [("", "-")]) == [0]
