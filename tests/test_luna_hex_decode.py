"""اختبارات luna_hex_decode — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_hex_decode import (
        bytes_to_hex,
        from_hex,
        hex_dump,
        hex_to_bytes,
        is_hex,
        to_hex,
        xor_hex,
)


def test_to_hex():
        assert to_hex("A") == "41"
        assert to_hex("") == ""


def test_roundtrip():
        for text in ("hello", "نص", "a b c"):
                assert from_hex(to_hex(text)) == text


def test_from_hex_spaces():
        assert from_hex("41 42") == "AB"


def test_from_hex_odd():
        try:
                from_hex("abc")
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_hex_to_bytes():
        assert hex_to_bytes("0102") == [1, 2]


def test_bytes_to_hex():
        assert bytes_to_hex([1, 2, 255]) == "0102ff"


def test_is_hex():
        assert is_hex("a1B2") is True
        assert is_hex("abc") is False
        assert is_hex("zz") is False


def test_xor_hex():
        assert xor_hex("0f0f", "ffff") == "f0f0"


def test_xor_mismatch():
        try:
                xor_hex("0f", "0f0f")
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_hex_dump():
        out = hex_dump("AB", width=4)
        assert out.startswith("0000")
        assert "41 42" in out
        assert "AB" in out
