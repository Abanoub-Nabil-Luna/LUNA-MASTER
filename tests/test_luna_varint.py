"""اختبارات luna_varint — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_varint import (
    decode,
    decode_many,
    decode_signed,
    encode,
    encode_many,
    encode_signed,
    size_of,
)


def test_single_byte_values():
    assert encode(0) == b"\x00"
    assert encode(1) == b"\x01"
    assert encode(127) == b"\x7f"
    assert decode(b"\x00") == (0, 1)
    assert decode(b"\x7f") == (127, 1)


def test_multi_byte_values():
    assert encode(128) == b"\x80\x01"
    assert encode(300) == b"\xac\x02"
    assert encode(16384) == b"\x80\x80\x01"


def test_round_trip_large():
    for value in [0, 1, 127, 128, 300, 2**31, 2**63 - 1, 2**70 + 5]:
        data = encode(value)
        assert decode(data) == (value, len(data))


def test_decode_returns_consumed_count():
    data = encode(300) + b"\xff"
    value, used = decode(data)
    assert value == 300
    assert used == 2


def test_decode_empty_raises():
    try:
        decode(b"")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_decode_truncated_raises():
    try:
        decode(b"\x80")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_decode_too_long_raises():
    data = b"\x80" * 11 + b"\x00"
    try:
        decode(data, max_bytes=10)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_negative_raises():
    try:
        encode(-5)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_many_round_trip():
    values = [0, 1, 128, 300, 2**20, 7]
    data = encode_many(values)
    assert decode_many(data) == values


def test_decode_many_with_count():
    data = encode_many([1, 2, 3])
    assert decode_many(data, count=2) == [1, 2]


def test_signed_round_trip():
    for value in [0, 1, -1, 64, -64, 123456, -123456]:
        data = encode_signed(value)
        assert decode_signed(data)[0] == value


def test_signed_zero_byte():
    assert encode_signed(0) == b"\x00"
    assert encode_signed(-1) == b"\x01"


def test_size_of():
    assert size_of(0) == 1
    assert size_of(127) == 1
    assert size_of(128) == 2
    assert size_of(2**63 - 1) == 9
