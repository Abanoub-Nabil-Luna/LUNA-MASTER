"""اختبارات luna_morse_codec — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_morse_codec import (
    decode_text,
    decode_word,
    encode_text,
    encode_word,
    is_valid_code,
    signal_pattern,
    timing_units,
    words_count,
)


def test_encode_sos():
    assert encode_text("SOS") == "... --- ..."


def test_encode_words():
    out = encode_text("HI YOU")
    assert out == ".... .. / -.-- --- ..-"


def test_encode_unknown_chars_dropped():
    assert encode_text("a#b") == ".- -..."


def test_decode_sos():
    assert decode_text("... --- ...") == "SOS"


def test_decode_words():
    assert decode_text(".... .. / -.-- --- ..-") == "HI YOU"


def test_decode_double_space_variant():
    assert decode_text(".... ..  -.-- --- ..-") == "HI YOU"


def test_decode_invalid_skipped():
    assert decode_text("....... --- ...") == "SOS"


def test_round_trip_sentence():
    text = "the quick brown fox 42"
    assert decode_text(encode_text(text)) == text


def test_encode_word_list():
    assert encode_word("AB") == [".-", "-..."]
    assert decode_word([".-", "-..."]) == "AB"


def test_is_valid_code():
    assert is_valid_code(".-") is True
    assert is_valid_code(".......") is False


def test_signal_pattern():
    assert signal_pattern("SOS") == "... --- ..."


def test_timing_units_lengths():
    assert timing_units("E E") == [1, 3, 1, 3, 7, 1]
    assert timing_units("") == []


def test_words_count():
    assert len(words_count("HI there #bad")) == 2
