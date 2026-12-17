"""اختبارات luna_pangram — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_pangram import (
    ARABIC_ALPHABET,
    is_arabic_pangram,
    is_pangram,
    missing_letters,
    pangram_degree,
    shortest_pangram_cover,
)


def test_pangram():
    assert is_pangram("The quick brown fox jumps over the lazy dog") is True
    assert is_pangram("Hello world") is False
    assert is_pangram("") is False
    assert is_pangram("abcdefghijklmnopqrstuvwxyZ!") is True


def test_missing():
    assert missing_letters("abc") == "defghijklmnopqrstuvwxyz"
    assert missing_letters("The quick brown fox jumps over the lazy dog") == ""
    assert missing_letters("") == "abcdefghijklmnopqrstuvwxyz"


def test_degree():
    assert pangram_degree("abc") == 0.12
    assert pangram_degree("abcdefghijklmnopqrstuvwxyz") == 1.0
    assert pangram_degree("") == 0.0


def test_cover():
    assert shortest_pangram_cover("The quick brown fox jumps over the lazy dog") == 43
    assert shortest_pangram_cover("abc") == -1
    assert shortest_pangram_cover("") == -1


def test_arabic():
    assert len(ARABIC_ALPHABET) == 28
    assert is_arabic_pangram("و" * 100) is False
    assert is_arabic_pangram(ARABIC_ALPHABET) is True
