"""اختبارات luna_adler32 — دفعة w6."""
import os
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_adler32 import adler32, adler32_hex, block_update, rolling_parts, update, verify


def test_known_vectors():
    assert adler32(b"") == 1
    assert adler32(b"Wikipedia") == 0x11E60398


def test_matches_zlib():
    for data in [b"hello world", b"abc", bytes(range(200))]:
        assert adler32(data) == zlib.adler32(data) & 0xFFFFFFFF


def test_str_input():
    assert adler32("مرحبا") == zlib.adler32("مرحبا".encode("utf-8")) & 0xFFFFFFFF


def test_initial_value():
    assert adler32(b"x", 1) == adler32(b"x")
    data = b"abc"
    assert update(1, data) == adler32(data)


def test_incremental_matches_single():
    data = b"chunked adler verification payload"
    total = adler32(data)
    acc = 1
    for piece in [data[i:i + 5] for i in range(0, len(data), 5)]:
        acc = update(acc, piece)
    assert acc == total


def test_hex():
    assert adler32_hex(b"") == "00000001"
    assert len(adler32_hex(b"data")) == 8


def test_rolling_parts():
    a, b = rolling_parts(b"")
    assert (a, b) == (1, 0)
    a, b = rolling_parts(b"a")
    assert (a, b) == (98, 98)


def test_verify():
    assert verify(b"Wikipedia", 0x11E60398) is True
    assert verify(b"Wikipedia", 0x00000001) is False


def test_block_update_matches():
    data = bytes(range(256)) * 4
    assert block_update(1, data, block_size=16) == adler32(data)
    assert block_update(1, data, block_size=1) == adler32(data)


def test_block_update_invalid_size():
    try:
        block_update(1, b"data", block_size=0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_sensitivity():
    assert adler32(b"aa") != adler32(b"ab")
    assert adler32(b"ab") != adler32(b"ba")
