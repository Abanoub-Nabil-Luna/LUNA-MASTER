# -*- coding: utf-8 -*-
"""اختبارات الأرقام العربية-الهندية (luna_arabic_indic_digits) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_arabic_indic_digits.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_arabic_indic_digits", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_tables_aligned(mod):
    assert len(mod.DIGITS_ASCII) == 10
    assert len(mod.DIGITS_ARABIC) == 10


def test_ascii_to_arabic(mod):
    assert mod.to_arabic_digits("2026") == "٢٠٢٦"


def test_mixed_ascii_to_arabic(mod):
    assert mod.to_arabic_digits("سنة 2026") == "سنة ٢٠٢٦"


def test_arabic_to_ascii(mod):
    assert mod.to_ascii_digits("٢٠٢٦") == "2026"


def test_mixed_arabic_to_ascii(mod):
    assert mod.to_ascii_digits("٥ عناصر") == "5 عناصر"


def test_roundtrip(mod):
    assert mod.to_ascii_digits(mod.to_arabic_digits("12345")) == "12345"


def test_non_digits_untouched(mod):
    assert mod.to_arabic_digits("أب، ج!") == "أب، ج!"
    assert mod.to_ascii_digits("أب، ج!") == "أب، ج!"


def test_has_arabic_true(mod):
    assert mod.has_arabic_digits("سنة ٢٠٢٦") is True


def test_has_arabic_false(mod):
    assert mod.has_arabic_digits("سنة 2026") is False


def test_empty_text(mod):
    assert mod.to_arabic_digits("") == ""
    assert mod.to_ascii_digits("") == ""
    assert mod.has_arabic_digits("") is False


def test_reject_non_string_to_arabic(mod):
    with pytest.raises(mod.DigitsError):
        mod.to_arabic_digits(2026)


def test_reject_non_string_to_ascii(mod):
    with pytest.raises(mod.DigitsError):
        mod.to_ascii_digits(None)


def test_reject_non_string_has(mod):
    with pytest.raises(mod.DigitsError):
        mod.has_arabic_digits([5])


def test_error_is_value_error(mod):
    assert issubclass(mod.DigitsError, ValueError)
