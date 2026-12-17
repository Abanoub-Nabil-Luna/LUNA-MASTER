# -*- coding: utf-8 -*-
"""اختبارات وسم حجم الذاكرة المؤقتة — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_cache_size_label.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_cache_size_label", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_three_labels(mod):
    assert mod.CACHE_LABELS == ("داخل الحد", "قريب من الحد", "فوق الحد")


def test_half_inside(mod):
    assert mod.cache_size_label(50, 100) == "داخل الحد"


def test_near_limit(mod):
    assert mod.cache_size_label(95, 100) == "قريب من الحد"


def test_exact_limit_near(mod):
    assert mod.cache_size_label(100, 100) == "قريب من الحد"


def test_over_limit(mod):
    assert mod.cache_size_label(150, 100) == "فوق الحد"


def test_low_bound_not_near(mod):
    assert mod.cache_size_label(89, 100) == "داخل الحد"


def test_ninety_is_near(mod):
    assert mod.cache_size_label(90, 100) == "قريب من الحد"


def test_zero_inside(mod):
    assert mod.cache_size_label(0, 100) == "داخل الحد"


def test_result_from_labels_only(mod):
    for size in (0, 10, 50, 91, 100, 200):
        assert mod.cache_size_label(size, 100) in mod.CACHE_LABELS


def test_reject_negative_size(mod):
    with pytest.raises(mod.CacheLabelError):
        mod.cache_size_label(-1, 100)


def test_reject_zero_limit(mod):
    with pytest.raises(mod.CacheLabelError):
        mod.cache_size_label(10, 0)


def test_reject_negative_limit(mod):
    with pytest.raises(mod.CacheLabelError):
        mod.cache_size_label(10, -5)


def test_reject_bool_size(mod):
    with pytest.raises(mod.CacheLabelError):
        mod.cache_size_label(True, 100)


def test_reject_float_limit(mod):
    with pytest.raises(mod.CacheLabelError):
        mod.cache_size_label(10, 100.0)


def test_error_is_value_error(mod):
    assert issubclass(mod.CacheLabelError, ValueError)
