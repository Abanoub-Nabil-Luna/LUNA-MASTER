# -*- coding: utf-8 -*-
"""اختبارات توحيد الألف (luna_alef_normalization_rules) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_alef_normalization_rules.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_alef_normalization_rules", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_all_alef_forms_unified(mod):
    assert mod.normalize_alef("أإآٱ") == "اااا"


def test_names_unified(mod):
    assert mod.normalize_alef("أحمد آدم") == "احمد ادم"


def test_plain_alef_untouched(mod):
    assert mod.normalize_alef("ابن") == "ابن"


def test_ya_off_by_default(mod):
    assert mod.normalize_alef("على") == "على"


def test_ya_on_with_flag(mod):
    assert mod.normalize_alef("على", True) == "علي"


def test_taa_off_by_default(mod):
    assert mod.normalize_alef("مدرسة") == "مدرسة"


def test_taa_on_with_flag(mod):
    assert mod.normalize_alef("مدرسة", False, True) == "مدرسه"


def test_search_normalizer_all_flags(mod):
    assert mod.normalize_for_search("إلى المدرسة") == "الي المدرسه"


def test_latin_and_digits_untouched(mod):
    assert mod.normalize_alef("abc 123") == "abc 123"


def test_idempotent(mod):
    once = mod.normalize_alef("أإآىة", True, True)
    assert mod.normalize_alef(once, True, True) == once


def test_stats_counts(mod):
    stats = mod.normalization_stats("أىة", True, True)
    assert stats == {"alef": 1, "ya": 1, "taa": 1}


def test_stats_zero_for_clean(mod):
    assert mod.normalization_stats("سلام") == {"alef": 0, "ya": 0, "taa": 0}


def test_empty_text(mod):
    assert mod.normalize_alef("") == ""
    assert mod.normalize_for_search("") == ""


def test_reject_non_bool_flag(mod):
    with pytest.raises(mod.AlefNormalizeError):
        mod.normalize_alef("نص", "نعم")


def test_reject_non_string(mod):
    with pytest.raises(mod.AlefNormalizeError):
        mod.normalize_alef(10)
    with pytest.raises(mod.AlefNormalizeError):
        mod.normalize_for_search(None)


def test_error_is_value_error(mod):
    assert issubclass(mod.AlefNormalizeError, ValueError)
