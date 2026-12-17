"""اختبارات RLE: ترميز حتمي، فك صارم، ودورة مضمونة."""

import pytest

from modules.core.luna_rle_codec import (
    RleError,
    compression_ratio,
    decode,
    encode,
    roundtrip_ok,
)


def test_encode_runs_and_empty():
    assert encode("aaabb") == "a:3;b:2"
    assert encode("abc") == "a:1;b:1;c:1"
    assert encode("") == ""
    with pytest.raises(RleError) as wrong_type:
        encode(5)  # type: ignore[arg-type]
    assert wrong_type.value.code == "text_invalid"


def test_encode_rejects_reserved_chars():
    with pytest.raises(RleError) as err:
        encode("a:b")
    assert err.value.code == "reserved_char"
    with pytest.raises(RleError) as semi:
        encode("a;b")
    assert semi.value.code == "reserved_char"


def test_encode_is_deterministic():
    assert encode("aaabb") == encode("aa" + "a" + "bb")


def test_decode_roundtrip_exact():
    for text in ("", "a", "aaaaaaaaaa", "abababab", "سسسسسشش"):
        assert roundtrip_ok(text)


def test_decode_rejects_malformed_structures():
    cases = [
        ("a3", "pair_malformed"),
        ("a:2:b", "pair_malformed"),
        ("ab:2", "char_invalid"),
        ("a:02", "count_malformed"),
        ("a:", "count_malformed"),
        ("a:x", "count_malformed"),
        ("a:0", "count_malformed"),
    ]
    for encoded, expected in cases:
        with pytest.raises(RleError) as err:
            decode(encoded)
        assert err.value.code == expected


def test_decode_caps_total_length():
    with pytest.raises(RleError) as err:
        decode("a:100001")
    assert err.value.code == "count_out_of_range"
    with pytest.raises(RleError) as total:
        decode("a:60000;b:60000")
    assert total.value.code == "decoded_too_long"


def test_compression_ratio_reduced():
    assert compression_ratio("aaaa") == (1, 2)
    assert compression_ratio("") == (0, 1)
    assert compression_ratio("abc") == (1, 1)


def test_long_repetitive_roundtrip():
    text = "س" * 50_000 + "ص"
    assert roundtrip_ok(text)
    assert len(encode(text)) < 20
