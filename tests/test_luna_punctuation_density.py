# -*- coding: utf-8 -*-
"""اختبارات كثافة علامات الترقيم — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_punctuation_density.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_punctuation_density", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_plain_text_zero(mod):
    assert mod.punctuation_density_percent("أبجد") == 0


def test_empty_zero(mod):
    assert mod.punctuation_density_percent("") == 0


def test_spaces_only_zero(mod):
    assert mod.punctuation_density_percent("   ") == 0


def test_two_of_seven_is_28(mod):
    assert mod.punctuation_density_percent("أ، ب. جده") == 28


def test_all_marks_hundred(mod):
    assert mod.punctuation_density_percent("،.؟") == 100


def test_arabic_comma_counted(mod):
    assert mod.punctuation_density_percent("أ،ب") == 33


def test_question_mark_counted(mod):
    assert mod.punctuation_density_percent("كيف؟") == 25


def test_spaces_excluded_from_denominator(mod):
    assert mod.punctuation_density_percent("أ .") == 50


def test_result_in_range(mod):
    for t in ("", "أ", "أ.", ".,.,.", "أبجد هوز"):
        assert 0 <= mod.punctuation_density_percent(t) <= 100


def test_ascii_semicolon_counted(mod):
    assert mod.punctuation_density_percent("أ;ب") == 33


def test_reject_non_str(mod):
    with pytest.raises(mod.PunctuationDensityError):
        mod.punctuation_density_percent(5)


def test_reject_none(mod):
    with pytest.raises(mod.PunctuationDensityError):
        mod.punctuation_density_percent(None)


def test_reject_bool(mod):
    with pytest.raises(mod.PunctuationDensityError):
        mod.punctuation_density_percent(True)


def test_error_is_value_error(mod):
    assert issubclass(mod.PunctuationDensityError, ValueError)
