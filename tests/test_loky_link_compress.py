# -*- coding: utf-8 -*-
"""اختبارات الضغط النصي (pytest)."""

import pytest

from modules.core.loky_link_compress import compress_if_worthy, rle_decode, rle_encode


def test_encode_runs():
    assert rle_encode("") == ""
    assert rle_encode("a") == "a"
    assert rle_encode("aa") == "a2"
    assert rle_encode("aaaaabbb") == "a5b3"
    assert rle_encode("abc") == "abc"


def test_encode_runs_capped_at_nine():
    # 12 حرفًا متطابقًا: a9 ثم a3
    assert rle_encode("a" * 12) == "a9a3"
    assert rle_decode("a9a3") == "a" * 12


def test_decode_roundtrip():
    for s in ["", "a", "hello", "aaabbbccc", "mississippi"]:
        assert rle_decode(rle_encode(s)) == s


def test_decode_errors():
    with pytest.raises(ValueError):
        rle_decode("3a")  # رقم بلا حرف قبله
    with pytest.raises(ValueError):
        rle_decode("a2b3c")


def test_compress_worthy():
    r = compress_if_worthy("a" * 100)
    assert r.compressed and r.saved_percent >= 80
    assert rle_decode(r.text) == "a" * 100


def test_compress_not_worthy():
    s = "abcdefghij" * 5  # بلا تكرار متجاور
    r = compress_if_worthy(s)
    assert not r.compressed
    assert r.text == s and r.saved_percent == 0


def test_compress_empty():
    r = compress_if_worthy("")
    assert not r.compressed and r.text == "" and r.saved_percent == 0


def test_compress_worthiness_threshold():
    # توفير 10% بالضبط: "ab" * 10 → لا تكرار متجاور إطلاقًا: غير مجدي
    s = "a" * 10  # a10 غير مسموح، يصبح a9a → 3 أحرف من 10: مجدي
    r = compress_if_worthy(s)
    assert r.compressed
