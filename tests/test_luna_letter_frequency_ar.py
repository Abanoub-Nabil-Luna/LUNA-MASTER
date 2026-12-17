# -*- coding: utf-8 -*-
"""اختبارات تكرار الأحرف (luna_letter_frequency_ar) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_letter_frequency_ar.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_letter_frequency_ar", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_alphabet_size(mod):
    assert len(mod.ARABIC_LETTERS) == 28


def test_diacritic_chars_size(mod):
    assert len(mod.DIACRITIC_CHARS) == 9


def test_simple_word(mod):
    assert mod.letter_frequency("باب") == {"ب": 2, "ا": 1}


def test_diacritics_ignored(mod):
    assert mod.letter_frequency("بَاب") == mod.letter_frequency("باب")


def test_tatweel_ignored(mod):
    assert mod.letter_frequency("عـربي") == mod.letter_frequency("عربي")


def test_spaces_and_digits_ignored(mod):
    assert mod.letter_frequency("ب 123 ب") == {"ب": 2}


def test_latin_ignored(mod):
    assert mod.letter_frequency("abc أ") == {"أ": 1}


def test_empty_text(mod):
    assert mod.letter_frequency("") == {}


def test_order_first_occurrence(mod):
    result = mod.letter_frequency("جأبأ")
    keys = list(result.keys())
    assert keys == ["ج", "أ", "ب"]


def test_all_same_letter(mod):
    assert mod.letter_frequency("سسس") == {"س": 3}


def test_total_preserved(mod):
    text = "اللغة العربية جميلة"
    result = mod.letter_frequency(text)
    assert sum(result.values()) == 15


def test_reject_non_string(mod):
    with pytest.raises(mod.LetterFrequencyError):
        mod.letter_frequency(None)


def test_reject_int(mod):
    with pytest.raises(mod.LetterFrequencyError):
        mod.letter_frequency(5)


def test_error_is_value_error(mod):
    assert issubclass(mod.LetterFrequencyError, ValueError)
