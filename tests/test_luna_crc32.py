"""اختبارات luna_crc32 — دفعة w6."""
import os
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_crc32 import crc32, crc32_hex, crc32_int, table_checksum, update, verify


def test_known_vectors():
    assert crc32(b"123456789") == 0xCBF43926
    assert crc32(b"") == 0x00000000
    assert crc32(b"a") == 0xE8B7BE43


def test_matches_zlib():
    for data in [b"hello", b"The quick brown fox", bytes(range(255))]:
        assert crc32(data) == (zlib.crc32(data) & 0xFFFFFFFF)


def test_str_input_utf8():
    assert crc32("سلام") == zlib.crc32("سلام".encode("utf-8")) & 0xFFFFFFFF


def test_hex_format():
    assert crc32_hex(b"123456789") == "cbf43926"
    assert crc32_hex(b"") == "00000000"
    assert len(crc32_hex(b"x")) == 8


def test_incremental_update_matches_single_shot():
    data = b"split this payload into pieces"
    total = crc32(data)
    acc = 0
    for piece in [data[i:i + 7] for i in range(0, len(data), 7)]:
        acc = update(acc, piece)
    assert acc == total


def test_initial_value_semantics():
    data = b"abcdef"
    first = crc32(data)
    assert update(0, data) == first
    assert crc32(data, 0) == first


def test_verify():
    assert verify(b"123456789", 0xCBF43926) is True
    assert verify(b"123456789", 0x1) is False


def test_int_non_negative():
    assert 0 <= crc32_int(b"any") <= 0xFFFFFFFF


def test_table_checksum_matches_zlib_reference():
    table = []
    for byte in range(256):
        crc = byte
        for _ in range(8):
            if crc & 1:
                crc = (crc >> 1) ^ 0xEDB88320
            else:
                crc >>= 1
        table.append(crc)
    assert table_checksum() == (sum(table) & 0xFFFFFFFF)


def test_unicode_stability():
    v1 = crc32("نص عربي")
    v2 = crc32("نص عربي")
    assert v1 == v2
