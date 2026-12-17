"""اختبارات luna_valid_palindrome — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_valid_palindrome import (
    clean_text,
    is_palindrome_two_pointers,
    is_valid_palindrome,
    longest_palindromic_prefix,
    valid_palindrome_after_one_delete,
)


def test_clean():
    assert clean_text("A man, a plan!") == "amanaplan"
    assert clean_text("123") == "123"
    assert clean_text("") == ""


def test_valid():
    assert is_valid_palindrome("A man, a plan, a canal: Panama") is True
    assert is_valid_palindrome("race a car") is False
    assert is_valid_palindrome("") is True
    assert is_valid_palindrome(".,;") is True


def test_two_pointers_agrees():
    samples = ["Madam", "No lemon, no melon", "hello", "Was it a car or a cat I saw?"]
    for sample in samples:
        assert is_valid_palindrome(sample) == is_palindrome_two_pointers(sample)


def test_one_delete():
    assert valid_palindrome_after_one_delete("aba") is True
    assert valid_palindrome_after_one_delete("abca") is True
    assert valid_palindrome_after_one_delete("abc") is False
    assert valid_palindrome_after_one_delete("") is True


def test_prefix():
    assert longest_palindromic_prefix("abacaba!") == "abacaba"
    assert longest_palindromic_prefix("abcd") == "a"
    assert longest_palindromic_prefix("") == ""
