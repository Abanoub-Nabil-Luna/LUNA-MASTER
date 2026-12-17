# -*- coding: utf-8 -*-
"""اختبارات مفتاح الترتيب العربي (veio_sort_key_ar) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_sort_key_ar.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_sort_key_ar", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_basic_alpha_order(mod):
    assert mod.sort_strings_ar(["ب", "أ"]) == ["أ", "ب"]


def test_three_letters(mod):
    assert mod.sort_strings_ar(["ج", "أ", "ب"]) == ["أ", "ب", "ج"]


def test_tatweel_ignored(mod):
    assert mod.sort_key_ar("عـربي") == mod.sort_key_ar("عربي")


def test_diacritics_ignored(mod):
    assert mod.sort_key_ar("كَتاب") == mod.sort_key_ar("كتاب")


def test_diacritics_set_size(mod):
    assert len(mod.DIACRITICS) == 8


def test_spaces_stripped(mod):
    assert mod.sort_key_ar("  نص  ") == mod.sort_key_ar("نص")


def test_inner_spaces_collapsed(mod):
    assert mod.sort_key_ar("نص   طويل") == mod.sort_key_ar("نص طويل")


def test_stable_equal_keys(mod):
    items = ["كَتاب", "كتاب"]
    assert mod.sort_strings_ar(items) == ["كَتاب", "كتاب"]


def test_original_not_mutated(mod):
    items = ["ب", "أ"]
    mod.sort_strings_ar(items)
    assert items == ["ب", "أ"]


def test_empty_list(mod):
    assert mod.sort_strings_ar([]) == []


def test_empty_string_key(mod):
    assert mod.sort_key_ar("   ") == ("",)


def test_reject_non_list(mod):
    with pytest.raises(mod.SortKeyError):
        mod.sort_strings_ar("نص")


def test_reject_non_string_item(mod):
    with pytest.raises(mod.SortKeyError):
        mod.sort_strings_ar(["أ", 3])


def test_reject_non_string_key(mod):
    with pytest.raises(mod.SortKeyError):
        mod.sort_key_ar(None)


def test_error_is_value_error(mod):
    assert issubclass(mod.SortKeyError, ValueError)
