# -*- coding: utf-8 -*-
"""اختبارات كلمات الأعداد (luna_number_in_words_ones) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_number_in_words_ones.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_number_in_words_ones", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_words_count(mod):
    assert len(mod.ONES_WORDS) == 10


def test_zero_word(mod):
    assert mod.number_word(0) == "صفر"


def test_one_word(mod):
    assert mod.number_word(1) == "واحد"


def test_two_word(mod):
    assert mod.number_word(2) == "اثنان"


def test_five_word(mod):
    assert mod.number_word(5) == "خمسة"


def test_nine_word(mod):
    assert mod.number_word(9) == "تسعة"


def test_all_words_from_table(mod):
    for index, word in enumerate(mod.ONES_WORDS):
        assert mod.number_word(index) == word


def test_supported_range(mod):
    for number in range(0, 10):
        assert mod.is_supported(number) is True


def test_unsupported_outside(mod):
    assert mod.is_supported(10) is False
    assert mod.is_supported(-1) is False


def test_reject_ten(mod):
    with pytest.raises(mod.OnesWordsError):
        mod.number_word(10)


def test_reject_negative(mod):
    with pytest.raises(mod.OnesWordsError):
        mod.number_word(-1)


def test_message_mentions_range(mod):
    with pytest.raises(mod.OnesWordsError) as excinfo:
        mod.number_word(12)
    assert "0..9" in str(excinfo.value)


def test_reject_bool(mod):
    with pytest.raises(mod.OnesWordsError):
        mod.number_word(True)


def test_reject_non_int(mod):
    with pytest.raises(mod.OnesWordsError):
        mod.number_word("3")


def test_error_is_value_error(mod):
    assert issubclass(mod.OnesWordsError, ValueError)
