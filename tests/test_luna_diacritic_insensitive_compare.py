# -*- coding: utf-8 -*-
"""اختبارات المقارنة المتساهلة (luna_diacritic_insensitive_compare) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_diacritic_insensitive_compare.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_diacritic_insensitive_compare", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_marks_stripped(mod):
    assert mod.strip_marks("مُحَمَّد") == "محمد"


def test_has_marks(mod):
    assert mod.has_marks("كِتَاب") is True
    assert mod.has_marks("كتاب") is False


def test_alef_unified(mod):
    assert mod.normalize_for_compare("أحمد إبراهيم") == "احمد ابراهيم"


def test_ya_unified(mod):
    assert mod.normalize_for_compare("على") == "علي"


def test_taa_unified(mod):
    assert mod.normalize_for_compare("مدرسة") == "مدرسه"


def test_compare_with_marks(mod):
    assert mod.compare_loose("مُحَمَّد", "محمد") is True


def test_compare_alef_forms(mod):
    assert mod.compare_loose("آدم", "ادم") is True


def test_compare_ya_taa(mod):
    assert mod.compare_loose("على المدرسة", "علي المدرسه") is True


def test_compare_different_words(mod):
    assert mod.compare_loose("كتاب", "كتوب") is False


def test_compare_empty(mod):
    assert mod.compare_loose("", "") is True


def test_latin_untouched(mod):
    assert mod.normalize_for_compare("ABC 123") == "ABC 123"


def test_normalize_idempotent(mod):
    once = mod.normalize_for_compare("مُدرَسة على آثارٍ")
    assert mod.normalize_for_compare(once) == once


def test_reject_non_string(mod):
    with pytest.raises(mod.DiCompareError):
        mod.compare_loose("نص", 5)
    with pytest.raises(mod.DiCompareError):
        mod.strip_marks(None)
    with pytest.raises(mod.DiCompareError):
        mod.has_marks(1.5)


def test_error_is_value_error(mod):
    assert issubclass(mod.DiCompareError, ValueError)
