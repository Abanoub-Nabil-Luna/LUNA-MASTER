# -*- coding: utf-8 -*-
"""اختبارات عدّاد طول الإدخال (veio_input_length_counter) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_input_length_counter.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_input_length_counter", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_units_supported(mod):
    assert mod.UNITS == ("chars", "utf8")


def test_chars_ascii(mod):
    assert mod.measure_length("abc", "chars") == 3


def test_chars_arabic(mod):
    assert mod.measure_length("أب", "chars") == 2


def test_utf8_arabic_bytes(mod):
    assert mod.measure_length("أب", "utf8") == 4


def test_default_unit_chars(mod):
    assert mod.measure_length("abcd") == 4


def test_empty_text(mod):
    assert mod.measure_length("", "chars") == 0
    assert mod.measure_length("", "utf8") == 0


def test_verdict_within(mod):
    verdict = mod.length_verdict("abc", 3)
    assert verdict["within"] is True
    assert verdict["over"] == 0
    assert verdict["length"] == 3
    assert verdict["limit"] == 3


def test_verdict_over(mod):
    verdict = mod.length_verdict("abcd", 3)
    assert verdict["within"] is False
    assert verdict["over"] == 1


def test_verdict_utf8(mod):
    verdict = mod.length_verdict("أب", 3, "utf8")
    assert verdict["within"] is False
    assert verdict["over"] == 1


def test_verdict_keys(mod):
    verdict = mod.length_verdict("a", 2)
    assert set(verdict.keys()) == {"length", "limit", "within", "over"}


def test_reject_non_string_text(mod):
    with pytest.raises(mod.InputLengthError):
        mod.measure_length(None)


def test_reject_unknown_unit(mod):
    with pytest.raises(mod.InputLengthError):
        mod.measure_length("abc", "words")


def test_reject_zero_limit(mod):
    with pytest.raises(mod.InputLengthError):
        mod.length_verdict("a", 0)


def test_reject_negative_limit(mod):
    with pytest.raises(mod.InputLengthError):
        mod.length_verdict("a", -2)


def test_reject_bool_limit(mod):
    with pytest.raises(mod.InputLengthError):
        mod.length_verdict("a", True)


def test_message_mentions_units(mod):
    with pytest.raises(mod.InputLengthError) as excinfo:
        mod.measure_length("a", "bytes")
    assert "chars" in str(excinfo.value)


def test_error_is_value_error(mod):
    assert issubclass(mod.InputLengthError, ValueError)
