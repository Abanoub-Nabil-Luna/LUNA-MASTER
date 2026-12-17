# -*- coding: utf-8 -*-
"""اختبارات منظف العرض الصفري (luna_zero_width_cleaner) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_zero_width_cleaner.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_zero_width_cleaner", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_zero_width_set_size(mod):
    assert len(mod.ZERO_WIDTH_CHARS) == 5


def test_chars_are_zero_width_like(mod):
    for char in mod.ZERO_WIDTH_CHARS:
        assert len(char) == 1
        assert ord(char) >= 0x200B
        assert ord(char) <= 0x200F


def test_has_true_zwsp(mod):
    assert mod.has_zero_width("أ\u200bب") is True


def test_has_true_rlm(mod):
    assert mod.has_zero_width("نص\u200f") is True


def test_has_false_plain(mod):
    assert mod.has_zero_width("نص نظيف") is False


def test_has_false_arabic_punct(mod):
    assert mod.has_zero_width("سؤال؟ جواب.") is False


def test_has_empty(mod):
    assert mod.has_zero_width("") is False


def test_strip_removes_zwsp(mod):
    assert mod.strip_zero_width("أ\u200bب") == "أب"


def test_strip_removes_all_types(mod):
    text = "أ\u200bب\u200cج\u200dد\u200eهـ\u200fو"
    assert mod.strip_zero_width(text) == "أبجدهـو"


def test_strip_keeps_spaces(mod):
    assert mod.strip_zero_width("أ ب ج") == "أ ب ج"


def test_strip_nothing(mod):
    assert mod.strip_zero_width("نص عادي") == "نص عادي"


def test_strip_empty(mod):
    assert mod.strip_zero_width("") == ""


def test_roundtrip_clean(mod):
    dirty = "كلمة\u200bأخرى\u200d"
    cleaned = mod.strip_zero_width(dirty)
    assert mod.has_zero_width(cleaned) is False


def test_reject_non_string_has(mod):
    with pytest.raises(mod.ZeroWidthError):
        mod.has_zero_width(None)


def test_reject_non_string_strip(mod):
    with pytest.raises(mod.ZeroWidthError):
        mod.strip_zero_width(5)


def test_error_is_value_error(mod):
    assert issubclass(mod.ZeroWidthError, ValueError)
