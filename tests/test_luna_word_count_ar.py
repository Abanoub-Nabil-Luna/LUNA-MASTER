# -*- coding: utf-8 -*-
"""اختبارات عدّاد الكلمات — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_word_count_ar.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_word_count_ar", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_three_words(mod):
    assert mod.count_words("أ ب ج") == 3


def test_one_word(mod):
    assert mod.count_words("كلمة") == 1


def test_empty_zero(mod):
    assert mod.count_words("") == 0


def test_spaces_only_zero(mod):
    assert mod.count_words("   ") == 0


def test_newline_and_tab_separators(mod):
    assert mod.count_words("أ\n\t ب") == 2


def test_multiple_spaces_collapse(mod):
    assert mod.count_words("أ    ب") == 2


def test_arabic_and_digits_mixed(mod):
    assert mod.count_words("عندي 3 كتب") == 3


def test_result_non_negative(mod):
    for t in ("", "أ", "أ ب ج د هـ", "\n\n"):
        assert mod.count_words(t) >= 0


def test_long_text_counts_all(mod):
    src = " ".join(["و"] * 25)
    assert mod.count_words(src) == 25


def test_leading_trailing_ignored(mod):
    assert mod.count_words("  أ ب  ") == 2


def test_reject_non_str(mod):
    with pytest.raises(mod.WordCountError):
        mod.count_words(5)


def test_reject_none(mod):
    with pytest.raises(mod.WordCountError):
        mod.count_words(None)


def test_reject_bool(mod):
    with pytest.raises(mod.WordCountError):
        mod.count_words(True)


def test_error_is_value_error(mod):
    assert issubclass(mod.WordCountError, ValueError)
