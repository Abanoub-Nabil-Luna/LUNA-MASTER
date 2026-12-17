"""اختبارات luna_base62 — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_base62 import (
    ALPHABET,
    decode_bytes,
    decode_fixed,
    decode_int,
    encode_bytes,
    encode_fixed,
    encode_int,
    is_valid,
    parse_sequence_id,
    sequence_id,
)


def test_zero_and_small():
    assert encode_int(0) == "0"
    assert decode_int("0") == 0
    assert encode_int(61) == "Z"
    assert decode_int("Z") == 61


def test_round_trip_samples():
    for value in [1, 10, 61, 62, 12345, 999999999, 2**40 + 7]:
        assert decode_int(encode_int(value)) == value


def test_known_encoding():
    assert encode_int(125) == "21"
    assert decode_int("21") == 125


def test_negative_raises():
    try:
        encode_int(-1)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_invalid_char_raises():
    try:
        decode_int("ab-cd")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_empty_raises():
    try:
        decode_int("")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_is_valid():
    assert is_valid("abcXYZ019") is True
    assert is_valid("") is False
    assert is_valid("ab c") is False
    assert is_valid("عربي") is False


def test_bytes_round_trip():
    for data in [b"\x01", b"hello", b"\x00\xff\x10", bytes(range(64))]:
        assert decode_bytes(encode_bytes(data)) == data


def test_bytes_empty():
    assert decode_bytes(encode_bytes(b"")) == b""


def test_bytes_marker_required():
    try:
        decode_bytes("abc")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_fixed_width():
    assert encode_fixed(5, 3) == "005"
    assert decode_fixed("005") == 5
    assert decode_fixed("0") == 0
    assert decode_fixed(encode_fixed(123456, 5)) == 123456


def test_fixed_too_small_raises():
    try:
        encode_fixed(999999, 2)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_sequence_ids():
    token = sequence_id("usr", 12345)
    assert token.startswith("usr_")
    prefix, value = parse_sequence_id(token)
    assert prefix == "usr"
    assert value == 12345


def test_alphabet_order():
    assert ALPHABET[0] == "0"
    assert ALPHABET[9] == "9"
    assert ALPHABET[10] == "a"
    assert ALPHABET[35] == "z"
    assert ALPHABET[36] == "A"
    assert len(ALPHABET) == 62
    assert len(set(ALPHABET)) == 62
