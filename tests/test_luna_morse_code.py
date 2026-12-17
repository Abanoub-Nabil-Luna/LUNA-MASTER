"""اختبارات luna_morse_code — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_morse_code import (
    can_encode,
    decode,
    duration_seconds,
    encode,
    is_morse,
    most_common_letter,
    signal_pattern,
)


def test_encode_sos():
    assert encode("SOS") == "... --- ..."


def test_encode_words():
    out = encode("hi you")
    assert out == ".... .. / -.-- --- ..-"


def test_encode_case_insensitive():
    assert encode("sos") == encode("SOS")


def test_encode_unsupported():
    try:
        encode("مرحبا")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_encode_empty():
    assert encode("") == ""
    assert encode("   ") == ""


def test_decode():
    assert decode("... --- ...") == "SOS"
    assert decode(".... .. / -.-- --- ..-") == "HI YOU"


def test_decode_unknown():
    try:
        decode("....---")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_roundtrip():
    for text in ["SOS", "HELLO WORLD", "A B 1 2"]:
        assert decode(encode(text)) == text


def test_is_morse():
    assert is_morse(".- / --") is True
    assert is_morse("hello") is False
    assert is_morse("") is False


def test_can_encode():
    assert can_encode("Hello!") is True
    assert can_encode("مرحبا") is False


def test_signal_pattern():
    assert signal_pattern(".-", dot="x", dash="y") == "xy"


def test_duration_seconds():
    assert duration_seconds(".", unit=1) == 1.0
    assert duration_seconds("-", unit=1) == 3.0
    assert duration_seconds(". -", unit=1) == 5.0
    assert duration_seconds(". / .", unit=1) == 5.0


def test_duration_bad_unit():
    try:
        duration_seconds(".", unit=0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_most_common_letter():
    assert most_common_letter("banana") == "A"
    assert most_common_letter("123") is None
