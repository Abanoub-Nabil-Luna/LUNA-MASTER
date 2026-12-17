# -*- coding: utf-8 -*-
"""اختبارات كثافة التشكيل (luna_diacritic_density) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_diacritic_density.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_diacritic_density", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_diacritics_set_size(mod):
    assert len(mod.DIACRITICS) == 8


def test_count_one(mod):
    assert mod.diacritic_count("كَتاب") == 1


def test_count_three(mod):
    assert mod.diacritic_count("كَتَابَ") == 3


def test_count_zero(mod):
    assert mod.diacritic_count("كتاب") == 0


def test_count_shadda_and_sukun(mod):
    assert mod.diacritic_count("مُدرَّسْ") == 3


def test_count_empty(mod):
    assert mod.diacritic_count("") == 0


def test_density_one_fifth(mod):
    assert mod.diacritic_density("كَتاب") == 0.2


def test_density_full_diacritized(mod):
    assert mod.diacritic_density("بَ") == 1.0


def test_density_plain_zero(mod):
    assert mod.diacritic_density("كتاب") == 0.0


def test_density_empty_zero(mod):
    assert mod.diacritic_density("") == 0.0


def test_density_three_decimals(mod):
    value = mod.diacritic_density("كَتابٍ")
    assert value == round(2 / 6, 3)


def test_reject_non_string_count(mod):
    with pytest.raises(mod.DiacriticDensityError):
        mod.diacritic_count(None)


def test_reject_non_string_density(mod):
    with pytest.raises(mod.DiacriticDensityError):
        mod.diacritic_density(5)


def test_error_is_value_error(mod):
    assert issubclass(mod.DiacriticDensityError, ValueError)
