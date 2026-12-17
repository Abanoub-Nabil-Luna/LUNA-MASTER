"""اختبارات luna_base32 — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_base32 import (
    decode,
    decode_hex,
    encode,
    encode_hex,
    hamming_bits,
    is_canonical,
)


def test_empty():
    assert encode(b"") == ""
    assert decode("") == b""


def test_known_vectors():
    assert encode(b"f") == "MY======"
    assert encode(b"fo") == "MZXQ===="
    assert encode(b"foo") == "MZXW6==="
    assert encode(b"foobar") == "MZXW6YTBOI======"


def test_round_trip_samples():
    for data in [b"a", b"ab", b"abc", b"abcd", b"abcde", b"Hello, World!", bytes(range(256))]:
        assert decode(encode(data)) == data


def test_decode_case_insensitive():
    assert decode("mzxw6===") == b"foo"


def test_decode_strips_padding_and_whitespace():
    assert decode("MZXW 6===\n") == b"foo"


def test_decode_invalid_raises():
    try:
        decode("MZXW6===1")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_decode_ignore_invalid():
    assert decode("MZXW6===1!", ignore_invalid=True) == b"foo"


def test_str_input_encoded_as_utf8():
    assert decode(encode("سلام")) == "سلام".encode("utf-8")


def test_hex_variant():
    assert encode_hex(b"foo") == "mzxw6"
    assert decode_hex("MZXW6") == b"foo"
    assert decode_hex(encode_hex(bytes(range(120)))) == bytes(range(120))


def test_is_canonical():
    assert is_canonical("MZXW6===") is True
    assert is_canonical("MZXW6") is True
    assert is_canonical("MZXW6==") is False
    assert is_canonical("ABCD1") is False
    assert is_canonical("") is True


def test_bitstring():
    assert " ".join(format(b, "08b") for b in b"f") == "01100110"


def test_hamming_bits():
    a = encode(b"foo")
    b = encode(b"fop")
    assert hamming_bits(a, b) >= 1
    assert hamming_bits(a, a) == 0


def test_hamming_length_mismatch():
    try:
        hamming_bits(b"a", b"ab")
        assert False, "expected ValueError"
    except ValueError:
        pass
