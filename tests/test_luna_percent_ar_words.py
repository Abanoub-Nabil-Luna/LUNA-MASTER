# -*- coding: utf-8 -*-
"""اختبارات عبارات النسب (luna_percent_ar_words) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_percent_ar_words.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_percent_ar_words", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_words_table(mod):
    assert mod.PERCENT_WORDS == {25: "الربع", 50: "النصف", 75: "ثلاثة أرباع", 100: "كامل"}


def test_phrase_fifty(mod):
    assert mod.percent_phrase(50) == "50 بالمئة"


def test_phrase_zero(mod):
    assert mod.percent_phrase(0) == "0 بالمئة"


def test_phrase_hundred(mod):
    assert mod.percent_phrase(100) == "100 بالمئة"


def test_phrase_seven(mod):
    assert mod.percent_phrase(7) == "7 بالمئة"


def test_word_quarter(mod):
    assert mod.percent_word(25) == "الربع"


def test_word_half(mod):
    assert mod.percent_word(50) == "النصف"


def test_word_three_quarters(mod):
    assert mod.percent_word(75) == "ثلاثة أرباع"


def test_word_full(mod):
    assert mod.percent_word(100) == "كامل"


def test_word_unknown_none(mod):
    assert mod.percent_word(30) is None
    assert mod.percent_word(0) is None


def test_reject_negative(mod):
    with pytest.raises(mod.PercentWordsError):
        mod.percent_phrase(-1)
    with pytest.raises(mod.PercentWordsError):
        mod.percent_word(-1)


def test_reject_over_hundred(mod):
    with pytest.raises(mod.PercentWordsError):
        mod.percent_phrase(101)


def test_reject_bool(mod):
    with pytest.raises(mod.PercentWordsError):
        mod.percent_word(True)


def test_reject_non_int(mod):
    with pytest.raises(mod.PercentWordsError):
        mod.percent_phrase("50")


def test_error_is_value_error(mod):
    assert issubclass(mod.PercentWordsError, ValueError)
