"""اختبارات luna_number_bases — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_number_bases import (
    bits_needed,
    convert,
    from_base,
    gray_decode,
    gray_encode,
    is_palindrome_in_base,
    to_base,
    to_binary,
    to_hex,
)


def test_to_base():
    assert to_base(255, 2) == "11111111"
    assert to_base(255, 16) == "ff"
    assert to_base(0, 8) == "0"
    assert to_base(-26, 10) == "-26"


def test_to_base_bad():
    try:
        to_base(5, 37)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_from_base():
    assert from_base("11111111", 2) == 255
    assert from_base("ff", 16) == 255
    assert from_base("-26", 10) == -26


def test_from_base_bad_digit():
    try:
        from_base("2g", 16)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_convert():
    assert convert("ff", 16, 2) == "11111111"
    assert convert("1010", 2, 10) == "10"


def test_to_binary():
    assert to_binary(5) == "101"
    assert to_binary(0) == "0"


def test_to_hex_width():
    assert to_hex(10, width=4) == "000a"
    assert to_hex(255) == "ff"


def test_bits_needed():
    assert bits_needed(0) == 1
    assert bits_needed(255) == 8
    assert bits_needed(256) == 9


def test_palindrome_base():
    assert is_palindrome_in_base(9, 2) is True
    assert is_palindrome_in_base(6, 2) is False


def test_gray_roundtrip():
    for n in (0, 1, 5, 42, 255):
        assert gray_decode(gray_encode(n)) == n
    assert gray_encode(1) == 1
    assert gray_encode(2) == 3
