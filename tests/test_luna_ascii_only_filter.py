# -*- coding: utf-8 -*-
"""اختبارات مرشح ASCII (luna_ascii_only_filter) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_ascii_only_filter.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_ascii_only_filter", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_ascii_only_unchanged(mod):
    assert mod.keep_ascii("abc 123!") == "abc 123!"


def test_arabic_removed(mod):
    assert mod.keep_ascii("أبc") == "c"


def test_arabic_word_removed(mod):
    assert mod.keep_ascii("مرحبا!") == "!"


def test_mixed_keeps_ascii_order(mod):
    assert mod.keep_ascii("aب1ج2") == "a12"


def test_emoji_removed(mod):
    assert mod.keep_ascii("ok 👍") == "ok "


def test_empty_text(mod):
    assert mod.keep_ascii("") == ""


def test_ratio_half(mod):
    assert mod.ascii_ratio("أa") == 0.5


def test_ratio_all_ascii(mod):
    assert mod.ascii_ratio("abc") == 1.0


def test_ratio_all_arabic(mod):
    assert mod.ascii_ratio("أب") == 0.0


def test_ratio_empty_is_one(mod):
    assert mod.ascii_ratio("") == 1.0


def test_ratio_rounding(mod):
    assert mod.ascii_ratio("aab") == 1.0
    assert mod.ascii_ratio("aأب") == round(1 / 3, 2)


def test_reject_non_string_keep(mod):
    with pytest.raises(mod.AsciiFilterError):
        mod.keep_ascii(None)


def test_reject_non_string_ratio(mod):
    with pytest.raises(mod.AsciiFilterError):
        mod.ascii_ratio(5)


def test_error_is_value_error(mod):
    assert issubclass(mod.AsciiFilterError, ValueError)
