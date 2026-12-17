"""اختبارات luna_percent_codec — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_percent_codec import (
    decode_bytes,
    decode_lenient,
    decode_strict,
    encode,
    encode_bytes,
    encode_lower,
    is_encoded,
    needs_encoding,
)


def test_encode_basic():
    assert encode("abc123") == "abc123"
    assert encode("a b") == "a%20b"
    assert encode("a/b") == "a%2Fb"
    assert encode("a&b") == "a%26b"


def test_encode_safe_chars():
    assert encode("a/b", safe="/") == "a/b"
    assert encode("a-b_c.d~e") == "a-b_c.d~e"


def test_encode_unicode():
    assert encode("أ") == "%D8%A3"
    assert encode_bytes("أ".encode("utf-8")) == "%D8%A3"


def test_round_trip_strict():
    for text in ["plain", "with space", "قيمة/عربية&معقدة", "sym!@#$%^*()"]:
        assert decode_strict(encode(text)) == text


def test_decode_strict_valid():
    assert decode_strict("%41%42") == "AB"
    assert decode_strict("a%20b") == "a b"
    assert decode_strict("%D8%A3") == "أ"


def test_decode_strict_invalid_raises():
    for bad in ["%", "%A", "%ZZ", "100%"]:
        try:
            decode_strict(bad)
            assert False, "expected ValueError for " + bad
        except ValueError:
            pass


def test_decode_strict_bad_utf8_raises():
    try:
        decode_strict("%FF%FE%FF")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_decode_lenient_keeps_garbage():
    assert decode_lenient("%A") == "%A"
    assert decode_lenient("%ZZ") == "%ZZ"
    assert decode_lenient("a%20b") == "a b"


def test_decode_bytes_raw():
    assert decode_bytes("%FF") == b"\xff"
    assert decode_bytes("A%20B") == b"A B"


def test_lower_encoding():
    assert encode_lower("a b") == "a%20b"
    assert encode_lower("أ") == "%d8%a3"


def test_is_encoded():
    assert is_encoded("a%20b") is True
    assert is_encoded("a%2") is False
    assert is_encoded("plain") is True


def test_needs_encoding():
    assert needs_encoding("plain text") is True
    assert needs_encoding("plain") is False
    assert needs_encoding("a/b", safe="/") is False


def test_bytes_direct():
    assert encode_bytes(b"\x00\x01") == "%00%01"
    assert decode_bytes(encode_bytes(bytes(range(256)))) == bytes(range(256))
