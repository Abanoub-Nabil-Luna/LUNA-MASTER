# -*- coding: utf-8 -*-
"""اختبارات قصّ العناوين (luna_window_title_ellipsis) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_window_title_ellipsis.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_window_title_ellipsis", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_short_untouched(mod):
    assert mod.middle_ellipsis("عنوان", 10) == "عنوان"


def test_exact_length_untouched(mod):
    text = "خمسة"
    assert mod.middle_ellipsis(text, len(text)) == text


def test_middle_cut_even(mod):
    assert mod.middle_ellipsis("abcdefgh", 5) == "ab…gh"


def test_middle_cut_head_floor(mod):
    assert mod.middle_ellipsis("abcdefg", 5) == "ab…fg"


def test_result_within_limit(mod):
    result = mod.middle_ellipsis("عنوان طويل جدًا للنافذة", 12)
    assert len(result) <= 12


def test_ellipsis_in_middle_position(mod):
    result = mod.middle_ellipsis("abcdefghij", 6)
    assert result[2] == "…"
    assert result == "abc…hij"


def test_custom_ellipsis(mod):
    assert mod.middle_ellipsis("abcdefgh", 6, "...") == "a...h"


def test_newlines_collapsed(mod):
    assert mod.title_for_display("سطر\nثانٍ", 20) == "سطر ثانٍ"


def test_newline_then_cut(mod):
    result = mod.title_for_display("بداية\nمنتصف طويل\nنهاية", 10)
    assert "\n" not in result
    assert len(result) <= 10


def test_reject_limit_too_small(mod):
    with pytest.raises(mod.TitleError):
        mod.middle_ellipsis("نص", 2)


def test_custom_ellipsis_allows_smaller_limit(mod):
    assert mod.middle_ellipsis("abcdef", 4, ".") == "ab.f"


def test_reject_bool_limit(mod):
    with pytest.raises(mod.TitleError):
        mod.middle_ellipsis("نص", True)


def test_reject_empty_ellipsis(mod):
    with pytest.raises(mod.TitleError):
        mod.middle_ellipsis("نص", 5, "")


def test_reject_non_string(mod):
    with pytest.raises(mod.TitleError):
        mod.middle_ellipsis(99, 10)
    with pytest.raises(mod.TitleError):
        mod.title_for_display(None, 10)


def test_error_is_value_error(mod):
    assert issubclass(mod.TitleError, ValueError)
