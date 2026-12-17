# -*- coding: utf-8 -*-
"""اختبارات تطبيع الوسوم (luna_tag_normalizer) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_tag_normalizer.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_tag_normalizer", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_strip_edges(mod):
    assert mod.normalize_tag("  مهمة  ") == "مهمة"


def test_collapse_inner_spaces(mod):
    assert mod.normalize_tag("  مهمة   عاجلة  ") == "مهمة عاجلة"


def test_case_preserved(mod):
    assert mod.normalize_tag("Todo List") == "Todo List"


def test_single_word_unchanged(mod):
    assert mod.normalize_tag("خطأ") == "خطأ"


def test_alias_known(mod):
    assert mod.alias_tag("tmam") == "تمام"
    assert mod.alias_tag("error") == "خطأ"
    assert mod.alias_tag("ok") == "سليم"


def test_alias_case_insensitive(mod):
    assert mod.alias_tag("TMAM") == "تمام"


def test_alias_unknown_passthrough(mod):
    assert mod.alias_tag("مهمة") == "مهمة"


def test_alias_normalizes_first(mod):
    assert mod.alias_tag("  todo   now  ") == "مهمة now"


def test_alias_table_size(mod):
    assert len(mod.TAG_ALIASES) == 4


def test_reject_empty(mod):
    with pytest.raises(mod.TagNormalizeError):
        mod.normalize_tag("   ")


def test_reject_non_string(mod):
    with pytest.raises(mod.TagNormalizeError):
        mod.normalize_tag(7)


def test_reject_too_long(mod):
    with pytest.raises(mod.TagNormalizeError):
        mod.normalize_tag("ا" * 65)


def test_max_length_accepted(mod):
    word = "ا" * 64
    assert mod.normalize_tag(word) == word


def test_message_mentions_bounds(mod):
    with pytest.raises(mod.TagNormalizeError) as excinfo:
        mod.normalize_tag("ا" * 100)
    assert "1..64" in str(excinfo.value)


def test_error_is_value_error(mod):
    assert issubclass(mod.TagNormalizeError, ValueError)
