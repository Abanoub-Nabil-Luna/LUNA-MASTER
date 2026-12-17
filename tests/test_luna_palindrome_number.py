"""اختبارات luna_palindrome_number — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_palindrome_number import (
    is_palindrome_number,
    is_palindrome_string,
    next_palindrome,
    palindrome_count_digits,
    reverse_number,
)


def test_palindrome_number():
    assert is_palindrome_number(121) is True
    assert is_palindrome_number(12321) is True
    assert is_palindrome_number(-121) is False
    assert is_palindrome_number(10) is False
    assert is_palindrome_number(0) is True
    assert is_palindrome_number(7) is True


def test_agreement():
    for value in (121, 1221, 123, 9, 1001, 12345):
        assert is_palindrome_number(value) == is_palindrome_string(value)


def test_next():
    assert next_palindrome(121) == 131
    assert next_palindrome(9) == 11
    assert next_palindrome(199) == 202
    assert next_palindrome(0) == 1


def test_count():
    assert palindrome_count_digits(1) == 9
    assert palindrome_count_digits(2) == 9
    assert palindrome_count_digits(3) == 90
    assert palindrome_count_digits(0) == 0


def test_reverse():
    assert reverse_number(123) == 321
    assert reverse_number(-45) == -54
    assert reverse_number(1000) == 1
    assert reverse_number(0) == 0
