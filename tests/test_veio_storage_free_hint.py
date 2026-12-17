# -*- coding: utf-8 -*-
"""اختبارات وسم المساحة الحرة — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_storage_free_hint.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_storage_free_hint", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


_GIB = 1073741824


def test_four_labels(mod):
    assert mod.STORAGE_HINTS == ("حرج", "منخفض", "مقبول", "جيد")


def test_zero_critical(mod):
    assert mod.storage_free_hint(0) == "حرج"


def test_just_under_gib_critical(mod):
    assert mod.storage_free_hint(_GIB - 1) == "حرج"


def test_one_gib_low(mod):
    assert mod.storage_free_hint(_GIB) == "منخفض"


def test_two_gib_low(mod):
    assert mod.storage_free_hint(2 * _GIB) == "منخفض"


def test_five_gib_acceptable(mod):
    assert mod.storage_free_hint(5 * _GIB) == "مقبول"


def test_nineteen_gib_acceptable(mod):
    assert mod.storage_free_hint(19 * _GIB) == "مقبول"


def test_twenty_gib_good(mod):
    assert mod.storage_free_hint(20 * _GIB) == "جيد"


def test_result_from_labels_only(mod):
    for gib in (0, 1, 3, 7, 15, 30):
        assert mod.storage_free_hint(gib * _GIB) in mod.STORAGE_HINTS


def test_reject_negative(mod):
    with pytest.raises(mod.StorageHintError):
        mod.storage_free_hint(-1)


def test_reject_bool(mod):
    with pytest.raises(mod.StorageHintError):
        mod.storage_free_hint(True)


def test_reject_float(mod):
    with pytest.raises(mod.StorageHintError):
        mod.storage_free_hint(1.5)


def test_reject_str(mod):
    with pytest.raises(mod.StorageHintError):
        mod.storage_free_hint("100")


def test_error_is_value_error(mod):
    assert issubclass(mod.StorageHintError, ValueError)
