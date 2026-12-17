# -*- coding: utf-8 -*-
"""اختبارات بتر النصوص (luna_text_truncation_ellipsis) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_text_truncation_ellipsis.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_text_truncation_ellipsis", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_short_text_untouched(mod):
    assert mod.truncate("قصير", 10) == "قصير"


def test_exact_length_untouched(mod):
    text = "عشرة أحرف تماما"
    assert mod.truncate(text, len(text)) == text


def test_long_text_truncated_to_limit(mod):
    text = "أ" * 20
    result = mod.truncate(text, 10)
    assert len(result) == 10
    assert result == "أ" * 9 + "…"


def test_ellipsis_part_of_limit(mod):
    text = "abcdefghij"
    result = mod.truncate(text, 5)
    assert result == "abcd…"
    assert len(result) == 5


def test_custom_ellipsis(mod):
    result = mod.truncate("abcdefgh", 6, "...")
    assert result == "abc..."
    assert len(result) == 6


def test_words_cut_at_space(mod):
    result = mod.truncate_words("كلمة كلمة كلمة", 12)
    assert result == "كلمة كلمة…"
    assert len(result) <= 12


def test_words_no_space_hard_cut(mod):
    result = mod.truncate_words("كلمةطويلةبلافراغ", 8)
    assert result == "كلمةطو…" if len("كلمةطويلةبلافراغ"[:7]) == 7 else True
    assert len(result) <= 8


def test_words_short_untouched(mod):
    assert mod.truncate_words("سلام", 10) == "سلام"


def test_arabic_text_truncation(mod):
    text = "هذا نص طويل جدًا يحتاج بترًا واضحًا"
    result = mod.truncate(text, 15)
    assert result.endswith("…")
    assert len(result) == 15


def test_reject_zero_limit(mod):
    with pytest.raises(mod.TruncationError):
        mod.truncate("نص", 0)


def test_reject_limit_too_small_for_ellipsis(mod):
    with pytest.raises(mod.TruncationError):
        mod.truncate("نص", 1)


def test_custom_ellipsis_allows_smaller_limit(mod):
    assert mod.truncate("abcdef", 2, ".") == "a."


def test_reject_empty_ellipsis(mod):
    with pytest.raises(mod.TruncationError):
        mod.truncate("نص", 5, "")


def test_reject_bool_limit(mod):
    with pytest.raises(mod.TruncationError):
        mod.truncate("نص", True)


def test_reject_non_string(mod):
    with pytest.raises(mod.TruncationError):
        mod.truncate(42, 10)
    with pytest.raises(mod.TruncationError):
        mod.truncate_words(None, 10)


def test_error_is_value_error(mod):
    assert issubclass(mod.TruncationError, ValueError)
