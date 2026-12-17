# -*- coding: utf-8 -*-
"""اختبارات مقدمات الهاتف (luna_phone_prefix_country) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_phone_prefix_country.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_phone_prefix_country", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_table_size(mod):
    assert len(mod.PREFIX_COUNTRIES) == 5


def test_egypt(mod):
    assert mod.country_for_prefix("+20") == "مصر"


def test_saudi(mod):
    assert mod.country_for_prefix("+966") == "السعودية"


def test_uae(mod):
    assert mod.country_for_prefix("+971") == "الإمارات"


def test_jordan(mod):
    assert mod.country_for_prefix("+962") == "الأردن"


def test_qatar(mod):
    assert mod.country_for_prefix("+974") == "قطر"


def test_unknown_none(mod):
    assert mod.country_for_prefix("+999") is None


def test_without_plus(mod):
    assert mod.country_for_prefix("20") == "مصر"


def test_with_spaces(mod):
    assert mod.country_for_prefix("  +966  ") == "السعودية"


def test_normalize_adds_plus(mod):
    assert mod.normalize_prefix("20") == "+20"


def test_normalize_keeps_plus(mod):
    assert mod.normalize_prefix("+20") == "+20"


def test_normalize_strips(mod):
    assert mod.normalize_prefix(" +971 ") == "+971"


def test_reject_empty_normalize(mod):
    with pytest.raises(mod.PhonePrefixError):
        mod.normalize_prefix("   ")


def test_reject_non_string_country(mod):
    with pytest.raises(mod.PhonePrefixError):
        mod.country_for_prefix(20)


def test_reject_non_string_normalize(mod):
    with pytest.raises(mod.PhonePrefixError):
        mod.normalize_prefix(None)


def test_error_is_value_error(mod):
    assert issubclass(mod.PhonePrefixError, ValueError)
