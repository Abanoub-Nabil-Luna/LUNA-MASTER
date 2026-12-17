# -*- coding: utf-8 -*-
"""اختبارات تقدير العرض (luna_text_width_estimate) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_text_width_estimate.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_text_width_estimate", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_threshold_value(mod):
    assert mod.WIDE_THRESHOLD == 0x2E80


def test_weight_value(mod):
    assert mod.WIDE_WEIGHT == 2


def test_arabic_one_each(mod):
    assert mod.estimate_width("أب") == 2


def test_latin_one_each(mod):
    assert mod.estimate_width("ab") == 2


def test_cjk_two_each(mod):
    assert mod.estimate_width("中文") == 4


def test_single_cjk(mod):
    assert mod.estimate_width("日") == 2


def test_mixed(mod):
    assert mod.estimate_width("a中b") == 4


def test_digits_and_punct_one(mod):
    assert mod.estimate_width("1.5?") == 4


def test_empty_zero(mod):
    assert mod.estimate_width("") == 0


def test_spaces_counted(mod):
    assert mod.estimate_width("أ ب") == 3


def test_below_threshold_is_one(mod):
    assert mod.estimate_width("\u2E7F") == 1


def test_at_threshold_is_two(mod):
    assert mod.estimate_width("\u2E80") == 2


def test_reject_non_string(mod):
    with pytest.raises(mod.WidthEstimateError):
        mod.estimate_width(None)


def test_reject_int(mod):
    with pytest.raises(mod.WidthEstimateError):
        mod.estimate_width(5)


def test_error_is_value_error(mod):
    assert issubclass(mod.WidthEstimateError, ValueError)
