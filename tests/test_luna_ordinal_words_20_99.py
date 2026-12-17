# -*- coding: utf-8 -*-
"""اختبارات الترتيبية 20..99 (luna_ordinal_words_20_99) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_ordinal_words_20_99.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_ordinal_words_20_99", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_tens_table_size(mod):
    assert len(mod.TENS) == 8


def test_ones_table_size(mod):
    assert len(mod.ONES) == 9


def test_twenty(mod):
    assert mod.ordinal_word_20_99(20) == "العشرون"


def test_twenty_one(mod):
    assert mod.ordinal_word_20_99(21) == "الحادي والعشرون"


def test_twenty_two(mod):
    assert mod.ordinal_word_20_99(22) == "الثاني والعشرون"


def test_thirty_three(mod):
    assert mod.ordinal_word_20_99(33) == "الثالث والثلاثون"


def test_forty_five(mod):
    assert mod.ordinal_word_20_99(45) == "الخامس والأربعون"


def test_fifty(mod):
    assert mod.ordinal_word_20_99(50) == "الخمسون"


def test_ninety(mod):
    assert mod.ordinal_word_20_99(90) == "التسعون"


def test_ninety_nine(mod):
    assert mod.ordinal_word_20_99(99) == "التاسع والتسعون"


def test_all_tens_from_table(mod):
    for tens, name in mod.TENS.items():
        assert mod.ordinal_word_20_99(tens) == name


def test_reject_nineteen(mod):
    with pytest.raises(mod.OrdinalRangeError):
        mod.ordinal_word_20_99(19)


def test_reject_hundred(mod):
    with pytest.raises(mod.OrdinalRangeError):
        mod.ordinal_word_20_99(100)


def test_message_mentions_range(mod):
    with pytest.raises(mod.OrdinalRangeError) as excinfo:
        mod.ordinal_word_20_99(10)
    assert "20..99" in str(excinfo.value)


def test_reject_bool(mod):
    with pytest.raises(mod.OrdinalRangeError):
        mod.ordinal_word_20_99(True)


def test_reject_non_int(mod):
    with pytest.raises(mod.OrdinalRangeError):
        mod.ordinal_word_20_99("25")


def test_error_is_value_error(mod):
    assert issubclass(mod.OrdinalRangeError, ValueError)
