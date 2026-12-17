# -*- coding: utf-8 -*-
"""اختبارات طول البادئة المشتركة (luna_common_prefix_length) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_common_prefix_length.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_common_prefix_length", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_arabic_prefix_three(mod):
    assert mod.common_prefix_length("استقبال", "استعلام") == 3


def test_identical_full(mod):
    assert mod.common_prefix_length("كتاب", "كتاب") == 4


def test_no_common(mod):
    assert mod.common_prefix_length("أ", "ب") == 0


def test_empty_first(mod):
    assert mod.common_prefix_length("", "نص") == 0


def test_empty_second(mod):
    assert mod.common_prefix_length("نص", "") == 0


def test_both_empty(mod):
    assert mod.common_prefix_length("", "") == 0


def test_one_char_common(mod):
    assert mod.common_prefix_length("كتاب", "كود") == 1


def test_prefix_of_shorter(mod):
    assert mod.common_prefix_length("مرحبا", "مرح") == 3


def test_cap_limits_result(mod):
    assert mod.common_prefix_length("كتاب", "كتاب", 2) == 2


def test_cap_above_length_no_effect(mod):
    assert mod.common_prefix_length("كتاب", "كتاب", 10) == 4


def test_cap_between_difference(mod):
    assert mod.common_prefix_length("استقبال", "استعلام", 2) == 2


def test_cap_none_default(mod):
    assert mod.common_prefix_length("أب", "أب", None) == 2


def test_reject_non_string_first(mod):
    with pytest.raises(mod.CommonPrefixError):
        mod.common_prefix_length(5, "نص")


def test_reject_non_string_second(mod):
    with pytest.raises(mod.CommonPrefixError):
        mod.common_prefix_length("نص", None)


def test_reject_zero_cap(mod):
    with pytest.raises(mod.CommonPrefixError):
        mod.common_prefix_length("أ", "أ", 0)


def test_reject_negative_cap(mod):
    with pytest.raises(mod.CommonPrefixError):
        mod.common_prefix_length("أ", "أ", -3)


def test_reject_bool_cap(mod):
    with pytest.raises(mod.CommonPrefixError):
        mod.common_prefix_length("أ", "أ", True)


def test_error_is_value_error(mod):
    assert issubclass(mod.CommonPrefixError, ValueError)
