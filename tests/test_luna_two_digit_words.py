# -*- coding: utf-8 -*-
"""اختبارات الأعداد من عشرة إلى تسعة وتسعين — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_two_digit_words.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_two_digit_words", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_ten(mod):
    assert mod.two_digit_words(10) == "عشرة"


def test_eleven(mod):
    assert mod.two_digit_words(11) == "أحد عشر"


def test_twelve(mod):
    assert mod.two_digit_words(12) == "اثنا عشر"


def test_twenty_one(mod):
    assert mod.two_digit_words(21) == "واحد وعشرون"


def test_thirty(mod):
    assert mod.two_digit_words(30) == "ثلاثون"


def test_forty_five(mod):
    assert mod.two_digit_words(45) == "خمسة وأربعون"


def test_ninety_nine(mod):
    assert mod.two_digit_words(99) == "تسعة وتسعون"


def test_all_results_non_empty(mod):
    for n in range(10, 100):
        assert mod.two_digit_words(n) != ""


def test_teens_contain_ashara_only_ten(mod):
    assert "عشرة" == mod.two_digit_words(10)


def test_compound_uses_waw(mod):
    for n in (21, 32, 43, 54, 65, 76, 87, 98):
        assert " و" in mod.two_digit_words(n)


def test_reject_nine(mod):
    with pytest.raises(mod.TwoDigitWordsError):
        mod.two_digit_words(9)


def test_reject_hundred(mod):
    with pytest.raises(mod.TwoDigitWordsError):
        mod.two_digit_words(100)


def test_reject_bool(mod):
    with pytest.raises(mod.TwoDigitWordsError):
        mod.two_digit_words(True)


def test_reject_float(mod):
    with pytest.raises(mod.TwoDigitWordsError):
        mod.two_digit_words(15.0)


def test_error_is_value_error(mod):
    assert issubclass(mod.TwoDigitWordsError, ValueError)
