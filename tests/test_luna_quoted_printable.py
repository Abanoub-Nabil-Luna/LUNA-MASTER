"""اختبارات luna_quoted_printable — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_quoted_printable import (
    count_encoded,
    decode,
    encode,
    encode_char,
    encode_bytes,
    escape_equals,
    is_valid,
    line_lengths,
    needs_encoding,
)


def test_encode_ascii_passthrough():
    assert encode("Hello World") == "Hello World"


def test_encode_equals():
    assert "3D" in encode("a=b")


def test_encode_high_bytes():
    encoded = encode("مرحبا")
    assert "D9" in encoded or "D8" in encoded


def test_roundtrip_ascii():
    text = "Hello = World, 123!"
    assert decode(encode(text)) == text


def test_roundtrip_arabic():
    text = "مرحبا بالعالم"
    assert decode(encode(text)) == text


def test_roundtrip_unicode_marks():
    text = "emoji: check check"
    assert decode(encode(text)) == text


def test_line_limits():
    text = "A" * 200
    encoded = encode(text, max_line=76)
    assert max(line_lengths(encoded)) <= 76


def test_encode_min_line():
    try:
        encode("x", max_line=2)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_encode_bytes():
    encoded = encode_bytes(b"\x00\xff")
    assert "=00" in encoded and "=FF" in encoded


def test_needs_encoding():
    assert needs_encoding("a") is False
    assert needs_encoding("=") is True
    assert needs_encoding(" ") is False
    assert needs_encoding("\x00") is True


def test_needs_encoding_multi_char():
    try:
        needs_encoding("ab")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_encode_char():
    assert encode_char("a") == "a"
    assert encode_char("=") == "=3D"


def test_is_valid():
    assert is_valid("Hello=20World") is True
    assert is_valid("Hello=2") is False
    assert is_valid("Hello=ZZ") is False


def test_escape_equals():
    assert escape_equals("a=b") == "a=3D"


def test_count_encoded():
    assert count_encoded("=3D=41 plain") == 2
