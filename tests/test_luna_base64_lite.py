"""اختبارات luna_base64_lite — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_base64_lite import (
        decode_base64,
        encode_base64,
        encode_base64_url,
        is_base64,
)


def test_encode_simple():
        assert encode_base64("Man") == "TWFu"


def test_encode_padding():
        assert encode_base64("Ma") == "TWE="
        assert encode_base64("M") == "TQ=="


def test_encode_arabic():
        out = encode_base64("لا")
        assert decode_base64(out) == "لا"


def test_roundtrip():
        for text in ("hello world", "نص عربي", "a", "ab", "abc", ""):
                assert decode_base64(encode_base64(text)) == text


def test_decode_bad_length():
        try:
                decode_base64("TWF")
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_decode_bad_char():
        try:
                decode_base64("TW*u")
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_url_safe():
        out = encode_base64_url("subjects?_d")
        assert "+" not in out and "/" not in out and "=" not in out


def test_is_base64():
        assert is_base64("TWFu") is True
        assert is_base64("TQ==") is True
        assert is_base64("TQ===") is False
        assert is_base64("hello world") is False
