# -*- coding: utf-8 -*-
"""اختبارات كلمات المئات (luna_hundreds_words_ar) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_hundreds_words_ar.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_hundreds_words_ar", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_table_size(mod):
    assert len(mod.HUNDREDS_WORDS) == 9


def test_hundred(mod):
    assert mod.hundred_word(100) == "مئة"


def test_two_hundred(mod):
    assert mod.hundred_word(200) == "مئتان"


def test_three_hundred(mod):
    assert mod.hundred_word(300) == "ثلاثمئة"


def test_five_hundred(mod):
    assert mod.hundred_word(500) == "خمسمئة"


def test_nine_hundred(mod):
    assert mod.hundred_word(900) == "تسعمئة"


def test_all_from_table(mod):
    for number, word in mod.HUNDREDS_WORDS.items():
        assert mod.hundred_word(number) == word


def test_supported_multiples(mod):
    for number in range(100, 1000, 100):
        assert mod.is_supported_hundred(number) is True


def test_unsupported_half(mod):
    assert mod.is_supported_hundred(350) is False


def test_unsupported_thousand(mod):
    assert mod.is_supported_hundred(1000) is False


def test_reject_fifty(mod):
    with pytest.raises(mod.HundredsWordsError):
        mod.hundred_word(50)


def test_reject_thousand(mod):
    with pytest.raises(mod.HundredsWordsError):
        mod.hundred_word(1000)


def test_message_mentions_range(mod):
    with pytest.raises(mod.HundredsWordsError) as excinfo:
        mod.hundred_word(1200)
    assert "100..900" in str(excinfo.value)


def test_reject_bool(mod):
    with pytest.raises(mod.HundredsWordsError):
        mod.hundred_word(True)


def test_reject_non_int(mod):
    with pytest.raises(mod.HundredsWordsError):
        mod.hundred_word("200")


def test_error_is_value_error(mod):
    assert issubclass(mod.HundredsWordsError, ValueError)
