# -*- coding: utf-8 -*-
"""اختبارات قاطع المقتبس (luna_quoted_string_splitter) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_quoted_string_splitter.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_quoted_string_splitter", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_simple_split(mod):
    assert mod.split_quoted("أ ب ج") == ["أ", "ب", "ج"]


def test_quoted_phrase_stays_together(mod):
    assert mod.split_quoted('أ "كلمتان متجاورتان" ب') == ["أ", "كلمتان متجاورتان", "ب"]


def test_quote_at_start(mod):
    assert mod.split_quoted('"عبارة كاملة" نهاية') == ["عبارة كاملة", "نهاية"]


def test_quote_at_end(mod):
    assert mod.split_quoted('بداية "عبارة كاملة"') == ["بداية", "عبارة كاملة"]


def test_multiple_spaces_no_empty_tokens(mod):
    assert mod.split_quoted("أ    ب") == ["أ", "ب"]


def test_empty_quoted_dropped(mod):
    assert mod.split_quoted('أ "" ب') == ["أ", "ب"]


def test_spaces_inside_quotes_kept(mod):
    tokens = mod.split_quoted('"أ ب ج"')
    assert tokens == ["أ ب ج"]


def test_no_tokens_for_empty(mod):
    assert mod.split_quoted("") == []
    assert mod.split_quoted("   ") == []


def test_unclosed_quote_detected(mod):
    assert mod.has_unclosed_quote('أ "ب') is True
    assert mod.has_unclosed_quote('أ "ب" ج') is False


def test_unclosed_quote_rejected(mod):
    with pytest.raises(mod.QuotedSplitError):
        mod.split_quoted('أ "ب ج')


def test_arabic_quotes_content(mod):
    assert mod.split_quoted('"مرحبا بالعالم" أو "سلام عليكم"') == ["مرحبا بالعالم", "سلام عليكم"]


def test_deterministic(mod):
    first = mod.split_quoted('س "نص طويل" آخر')
    second = mod.split_quoted('س "نص طويل" آخر')
    assert first == second


def test_reject_non_string(mod):
    with pytest.raises(mod.QuotedSplitError):
        mod.split_quoted(5)
    with pytest.raises(mod.QuotedSplitError):
        mod.has_unclosed_quote(None)


def test_error_is_value_error(mod):
    assert issubclass(mod.QuotedSplitError, ValueError)
