# -*- coding: utf-8 -*-
"""اختبارات تقدير لف الأسطر — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_word_wrap_estimate.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_word_wrap_estimate", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_fits_one_line(mod):
    assert mod.wrapped_line_count("أ ب ج", 5) == 1


def test_exact_fit_one_line(mod):
    assert mod.wrapped_line_count("أ ب", 3) == 1


def test_wraps_to_two_lines(mod):
    assert mod.wrapped_line_count("أ ب ج", 3) == 2


def test_each_narrow_fit(mod):
    assert mod.wrapped_line_count("أ ب ج", 1) == 3


def test_long_word_own_line(mod):
    assert mod.wrapped_line_count("أ كلمةطويلة ب", 3) == 3


def test_empty_text_zero(mod):
    assert mod.wrapped_line_count("", 10) == 0


def test_spaces_only_zero(mod):
    assert mod.wrapped_line_count("   ", 10) == 0


def test_single_word_within_width(mod):
    assert mod.wrapped_line_count("كلمة", 5) == 1


def test_result_non_negative(mod):
    for text in ("أ", "أ ب", "أ ب ج د", ""):
        assert mod.wrapped_line_count(text, 2) >= 0


def test_reject_zero_width(mod):
    with pytest.raises(mod.WrapEstimateError):
        mod.wrapped_line_count("أ", 0)


def test_reject_negative_width(mod):
    with pytest.raises(mod.WrapEstimateError):
        mod.wrapped_line_count("أ", -3)


def test_reject_bool_width(mod):
    with pytest.raises(mod.WrapEstimateError):
        mod.wrapped_line_count("أ", True)


def test_reject_non_str_text(mod):
    with pytest.raises(mod.WrapEstimateError):
        mod.wrapped_line_count(42, 5)


def test_message_mentions_width(mod):
    with pytest.raises(mod.WrapEstimateError) as excinfo:
        mod.wrapped_line_count("أ", 0)
    assert "العرض" in str(excinfo.value)


def test_error_is_value_error(mod):
    assert issubclass(mod.WrapEstimateError, ValueError)
