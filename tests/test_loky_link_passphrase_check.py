# -*- coding: utf-8 -*-
"""اختبارات pytest النقية لفحص عبارة المرور."""
import pytest

from modules.core.loky_link_passphrase_check import acceptable, advice, label, score


def test_empty_and_common_weak():
    assert score("") == 0
    assert score("123456") == 0
    assert label(0) == "ضعيفة جدًا"


def test_strong_scores_high():
    s = score("ثلج-صقر-مفتاح-7Kx!")
    assert s >= 3
    assert acceptable("ثلج-صقر-مفتاح-7Kx!") is True


def test_common_word_penalized():
    with_c = score("password!123456789")
    without_c = score("zqxjwv!123456789")
    assert without_c > with_c
    assert any("شائعة" in a for a in advice("password!123456789"))


def test_repeated_penalized():
    assert score("abcdabcd") < score("abcdx7Yz!")
    assert any("تكرار" in a for a in advice("abcdabcd"))


def test_labels_ordered():
    assert [label(i) for i in range(5)] == [
        "ضعيفة جدًا", "ضعيفة", "مقبولة", "جيدة", "قوية"
    ]


def test_acceptable_threshold():
    assert acceptable("ab12") is False
    assert acceptable("abcdefghijkl12") is True


def test_long_input_rejected():
    with pytest.raises(ValueError):
        score("ا" * 300)


def test_advice_short_single_class():
    out = advice("abc")
    assert "14 حرفًا" in out[0]
    assert any("اخلط" in a for a in out)
