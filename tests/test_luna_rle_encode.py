"""اختبارات luna_rle_encode — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_rle_encode import (
    compression_ratio,
    decode,
    decode_pairs,
    encode,
    encode_digits_only,
    encode_pairs,
    expand_to_fixed,
    is_lossless,
    longest_run,
    runs,
)


def test_encode_basic():
    assert encode("aaabb") == "a3b2"
    assert encode("abc") == "abc"
    assert encode("") == ""
    assert encode("a") == "a"
    assert encode("aaaaaaaaaa") == "a10"


def test_encode_pairs():
    assert encode_pairs("aab") == [("a", 2), ("b", 1)]
    assert encode_pairs("") == []


def test_decode():
    assert decode("a3b2") == "aaabb"
    assert decode("abc") == "abc"
    assert decode("a10") == "a" * 10
    assert decode("") == ""


def test_decode_pairs():
    assert decode_pairs([("a", 2), ("b", 1)]) == "aab"


def test_decode_pairs_bad():
    try:
        decode_pairs([("a", 0)])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_roundtrip():
    for text in ["aaabbbccc", "abc", "mississippi", "zzz", "x"]:
        assert is_lossless(text) is True


def test_compression_ratio():
    assert compression_ratio("aaaa") == 0.5
    assert compression_ratio("") == 1.0
    assert compression_ratio("abc") == 1.0


def test_runs():
    assert runs("aabbb") == [("a", 2), ("b", 3)]


def test_longest_run():
    assert longest_run("aabbbcc") == ("b", 3)
    assert longest_run("") == ("", 0)


def test_encode_digits_only():
    assert encode_digits_only("a1a1") == "a2a2"
    assert encode_digits_only("12") == ""


def test_expand_to_fixed():
    assert expand_to_fixed("a3", 5) == "aaa  "
    assert expand_to_fixed("a10", 4) == "aaaa"
