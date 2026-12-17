# -*- coding: utf-8 -*-
"""اختبارات luna_title_case_ascii — عقد التحويل محفوظ بالكامل."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_title_case_ascii.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_title_case_ascii", _MODULE_PATH)
    assert spec is not None and spec.loader is not None
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_basic_title_case(mod):
    assert mod.to_title_case_ascii("hello world") == "Hello World"


def test_forces_rest_lowercase(mod):
    assert mod.to_title_case_ascii("hELLO wORLD") == "Hello World"


def test_minor_word_mid(mod):
    assert mod.to_title_case_ascii("the lord of the rings") == "The Lord of the Rings"


def test_minor_first_and_last_capitalized(mod):
    assert mod.to_title_case_ascii("the cat in the hat") == "The Cat in the Hat"


def test_two_words_capitalized(mod):
    assert mod.to_title_case_ascii("the cat") == "The Cat"


def test_single_word(mod):
    assert mod.to_title_case_ascii("luna") == "Luna"


def test_punctuation_wrapped_word(mod):
    assert mod.to_title_case_ascii('(report) "done":') == '(Report) "Done":'


def test_numbers_preserved(mod):
    assert mod.to_title_case_ascii("2024 luna report v2") == "2024 Luna Report V2"


def test_arabic_untouched(mod):
    src = "تحديث لونا الجديد"
    assert mod.to_title_case_ascii(src) == src


def test_whitespace_preserved(mod):
    src = "  a   b\tc\n\nd "
    assert mod.to_title_case_ascii(src) == "  A   B\tC\n\nD "


def test_empty_and_spaces(mod):
    assert mod.to_title_case_ascii("") == ""
    assert mod.to_title_case_ascii("   ") == "   "


def test_apostrophe(mod):
    assert mod.to_title_case_ascii("don't stop") == "Don't Stop"


def test_type_error_arabic(mod):
    with pytest.raises(mod.TitleCaseAsciiError) as ei:
        mod.to_title_case_ascii(123)
    assert "نصًا" in str(ei.value)
