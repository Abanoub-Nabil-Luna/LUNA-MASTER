"""اختبارات luna_run_length — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_run_length import (
    compression_ratio,
    rle_decode,
    rle_encode,
    rle_pairs,
    rle_pairs_expand,
)


def test_encode():
    assert rle_encode("aaabbc") == "a3b2c1"
    assert rle_encode("") == ""
    assert rle_encode("a") == "a1"
    assert rle_encode("wwwwaaadexxxxxx") == "w4a3d1e1x6"


def test_decode():
    assert rle_decode("a3b2c1") == "aaabbc"
    assert rle_decode("a12b1") == "aaaaaaaaaaaab"
    assert rle_decode("x1") == "x"


def test_decode_bad():
    try:
        rle_decode("ab")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_round_trip():
    for text in ("abc", "aaa", "mississippi", "zzzz"):
        assert rle_decode(rle_encode(text)) == text


def test_pairs():
    assert rle_pairs([1, 1, 2]) == [(1, 2), (2, 1)]
    assert rle_pairs([]) == []
    assert rle_pairs_expand([(1, 2), (2, 1)]) == [1, 1, 2]
    assert rle_pairs_expand([]) == []


def test_ratio():
    assert compression_ratio("aaaa") == 0.25
    assert compression_ratio("") == 0.0
