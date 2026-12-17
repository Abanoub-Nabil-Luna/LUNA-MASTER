"""اختبارات luna_reverse_words — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_reverse_words import (
        is_palindrome_sentence,
        reverse_by_delimiter,
        reverse_each_word,
        reverse_letters,
        reverse_lines,
        reverse_pairs,
        reverse_preserve_arabic,
        reverse_words,
)


def test_reverse_words():
        assert reverse_words("أنا أحب البرمجة") == "البرمجة أحب أنا"
        assert reverse_words("one") == "one"
        assert reverse_words("") == ""


def test_reverse_letters():
        assert reverse_letters("abc") == "cba"


def test_reverse_each_word():
        assert reverse_each_word("hello world") == "olleh dlrow"


def test_reverse_preserve_arabic():
        out = reverse_preserve_arabic("السلام عليكم")
        assert out == "عليكم السلام"


def test_reverse_by_delimiter():
        assert reverse_by_delimiter("a,b,c") == "c,b,a"
        assert reverse_by_delimiter("a|b", "|") == "b|a"


def test_reverse_lines():
        assert reverse_lines("1\n2\n3") == "3\n2\n1"


def test_reverse_pairs():
        assert reverse_pairs("a b c d".split()) == "b a d c"
        assert reverse_pairs("a b c".split()) == "b a c"
        assert reverse_pairs([]) == ""


def test_is_palindrome_sentence():
        assert is_palindrome_sentence("A man a plan a canal Panama") is True
        assert is_palindrome_sentence("hello") is False
