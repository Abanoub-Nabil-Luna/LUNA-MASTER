"""اختبارات luna_hexdump — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_hexdump import (
    ascii_column,
    checksum_like,
    diff_bytes,
    dump,
    dump_compact,
    from_hex,
    hex_preview,
    parse_dump,
    to_hex,
)


def test_dump_basic():
    lines = dump(b"ABC", width=16).split("\n")
    assert lines[0].startswith("00000000")
    assert "41 42 43" in lines[0]
    assert "|ABC|" in lines[0]


def test_dump_alignment():
    data = bytes(range(40))
    lines = dump(data, width=16).split("\n")
    assert len(lines) == 3
    assert lines[1].startswith("00000010")


def test_dump_non_printable():
    lines = dump(b"\x00\x01\x02").split("\n")
    assert "|...|" in lines[0]


def test_dump_empty():
    out = dump(b"")
    assert out == "00000000"


def test_dump_width_bounds():
    try:
        dump(b"x", width=0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_dump_compact():
    assert dump_compact(b"\xAB\xCD") == "AB CD"


def test_parse_dump_roundtrip():
    data = bytes(range(50))
    assert parse_dump(dump(data)) == data


def test_ascii_column():
    got = ascii_column(b"hi\x00")
    assert got == ["hi."]


def test_hex_preview():
    assert hex_preview(b"\x01\x02\x03\x04", limit=2) == "01 02 ..."
    assert hex_preview(b"\x01", limit=5) == "01"


def test_hex_preview_negative():
    try:
        hex_preview(b"a", limit=-1)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_checksum_like():
    assert checksum_like(b"\x01\x02") == 3


def test_diff_bytes():
    got = diff_bytes(b"\x01\x02\x03", b"\x01\x02\x04\x05")
    assert got["positions"] == 1
    assert got["length_diff"] == 1


def test_to_from_hex():
    text = to_hex(b"\xde\xad", sep=":")
    assert text == "de:ad"
    assert from_hex(text) == b"\xde\xad"


def test_from_hex_invalid():
    try:
        from_hex("abc")
        assert False, "expected ValueError"
    except ValueError:
        pass
