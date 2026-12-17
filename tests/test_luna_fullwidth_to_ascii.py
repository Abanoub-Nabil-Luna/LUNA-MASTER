# -*- coding: utf-8 -*-
"""اختبارات تحويل العرض الكامل (luna_fullwidth_to_ascii) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_fullwidth_to_ascii.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_fullwidth_to_ascii", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_tables_aligned(mod):
    assert len(mod.FULLWIDTH_CHARS) == len(mod.ASCII_CHARS)
    assert len(mod.FULLWIDTH_CHARS) == 70


def test_digits(mod):
    assert mod.normalize_fullwidth("２０２６") == "2026"


def test_uppercase(mod):
    assert mod.normalize_fullwidth("ＡＢＣ") == "ABC"


def test_lowercase(mod):
    assert mod.normalize_fullwidth("ｚ") == "z"


def test_punctuation(mod):
    assert mod.normalize_fullwidth("！？：；（），．") == "!?:;(),."


def test_mixed_text(mod):
    assert mod.normalize_fullwidth("سنة２０２６") == "سنة2026"


def test_arabic_untouched(mod):
    assert mod.normalize_fullwidth("مرحبا") == "مرحبا"


def test_ascii_unchanged(mod):
    assert mod.normalize_fullwidth("ABC 123") == "ABC 123"


def test_roundtrip_table(mod):
    assert mod.normalize_fullwidth(mod.FULLWIDTH_CHARS) == mod.ASCII_CHARS


def test_is_fullwidth_true(mod):
    assert mod.is_fullwidth("２０") is True


def test_is_fullwidth_false(mod):
    assert mod.is_fullwidth("20") is False


def test_is_fullwidth_empty(mod):
    assert mod.is_fullwidth("") is False


def test_empty_text(mod):
    assert mod.normalize_fullwidth("") == ""


def test_reject_non_string_normalize(mod):
    with pytest.raises(mod.FullwidthError):
        mod.normalize_fullwidth(None)


def test_reject_non_string_is(mod):
    with pytest.raises(mod.FullwidthError):
        mod.is_fullwidth(7)


def test_error_is_value_error(mod):
    assert issubclass(mod.FullwidthError, ValueError)
