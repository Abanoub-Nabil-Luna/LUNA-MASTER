# -*- coding: utf-8 -*-
"""اختبارات فحص النص اللاتيني — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_ascii_only_check.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_ascii_only_check", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_plain_english_true(mod):
    assert mod.is_ascii_only("hello world") is True


def test_arabic_false(mod):
    assert mod.is_ascii_only("مرحبا") is False


def test_mixed_false(mod):
    assert mod.is_ascii_only("abc\u0661") is False


def test_newline_false(mod):
    assert mod.is_ascii_only("line\n") is False


def test_tab_false(mod):
    assert mod.is_ascii_only("col\tvalue") is False


def test_empty_true(mod):
    assert mod.is_ascii_only("") is True


def test_space_true(mod):
    assert mod.is_ascii_only(" ") is True


def test_digits_true(mod):
    assert mod.is_ascii_only("12345") is True


def test_punctuation_true(mod):
    assert mod.is_ascii_only("!@#$%^&*()") is True


def test_result_is_bool(mod):
    for t in ("abc", "أبج", "", "x"):
        assert isinstance(mod.is_ascii_only(t), bool)


def test_reject_non_str(mod):
    with pytest.raises(mod.AsciiCheckError):
        mod.is_ascii_only(123)


def test_reject_none(mod):
    with pytest.raises(mod.AsciiCheckError):
        mod.is_ascii_only(None)


def test_reject_bool(mod):
    with pytest.raises(mod.AsciiCheckError):
        mod.is_ascii_only(True)


def test_error_is_value_error(mod):
    assert issubclass(mod.AsciiCheckError, ValueError)
