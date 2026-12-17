"""اختبارات luna_base85 — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_base85 import (
    decode,
    decode_text,
    decode_z,
    encode,
    encode_text,
    encode_z,
    expansion_ratio,
    is_valid,
)


def test_encode_deterministic():
    assert encode(b"\x00\x00\x00\x00") == encode(b"\x00\x00\x00\x00")


def test_encode_length():
    assert len(encode(b"a")) == 2
    assert len(encode(b"ab")) == 3
    assert len(encode(b"abc")) == 4
    assert len(encode(b"abcd")) == 5


def test_roundtrip_bytes():
    for data in [b"a", b"ab", b"abc", b"abcd", b"\x00\xff\x10\x20", b"Hello, World!"]:
        assert decode(encode(data)) == data, data


def test_roundtrip_binary_all_bytes():
    data = bytes(range(256))
    assert decode(encode(data)) == data


def test_decode_invalid_char():
    try:
        decode("~~~~~")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_decode_bad_group():
    try:
        decode("a")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_encode_z():
    data = b"\x00\x00\x00\x00" + b"hi"
    encoded = encode_z(data)
    assert "z" in encoded


def test_decode_z_roundtrip():
    data = b"\x00\x00\x00\x00abc\x00\x00\x00\x00"
    assert decode_z(encode_z(data)) == data


def test_text_roundtrip():
    text = "نص عربي للترميز 123"
    assert decode_text(encode_text(text)) == text


def test_is_valid():
    assert is_valid(encode(b"data")) is True
    assert is_valid("#####") is False


def test_expansion_ratio():
    assert expansion_ratio(b"") == 0.0
    assert expansion_ratio(b"abcd") == 1.25
