# -*- coding: utf-8 -*-
"""اختبارات فحص كثافة التشكيل — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_diacritic_heavy_check.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_diacritic_heavy_check", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_fully_vocalized_heavy(mod):
    assert mod.is_diacritic_heavy("مُحَمَّد") is True


def test_plain_light(mod):
    assert mod.is_diacritic_heavy("مرحبا") is False


def test_empty_false(mod):
    assert mod.is_diacritic_heavy("") is False


def test_non_arabic_false(mod):
    assert mod.is_diacritic_heavy("hello") is False


def test_digits_only_false(mod):
    assert mod.is_diacritic_heavy("123") is False


def test_marks_only_false(mod):
    assert mod.is_diacritic_heavy("\u064e\u064f") is False


def test_single_mark_two_letters_light(mod):
    assert mod.is_diacritic_heavy("كَتاب") is False


def test_half_boundary_light(mod):
    assert mod.is_diacritic_heavy("عَلَي") is False


def test_result_is_bool(mod):
    for t in ("مرحبا", "مُحَمَّد", "", "x"):
        assert isinstance(mod.is_diacritic_heavy(t), bool)


def test_spaces_ignored(mod):
    assert mod.is_diacritic_heavy("مُحَمَّد علي") is True


def test_reject_non_str(mod):
    with pytest.raises(mod.DiacriticCheckError):
        mod.is_diacritic_heavy(7)


def test_reject_none(mod):
    with pytest.raises(mod.DiacriticCheckError):
        mod.is_diacritic_heavy(None)


def test_reject_bool(mod):
    with pytest.raises(mod.DiacriticCheckError):
        mod.is_diacritic_heavy(True)


def test_error_is_value_error(mod):
    assert issubclass(mod.DiacriticCheckError, ValueError)
