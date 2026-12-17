# -*- coding: utf-8 -*-
"""اختبارات منسّق الأحجام (veio_units_formatter_bytes) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_units_formatter_bytes.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_units_formatter_bytes", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_zero(mod):
    assert mod.format_bytes(0) == "0 بايت"


def test_under_first_unit(mod):
    assert mod.format_bytes(512) == "512 بايت"
    assert mod.format_bytes(1023) == "1023 بايت"


def test_exact_kib(mod):
    assert mod.format_bytes(1024) == "1 ك.ب"


def test_fractional_kib(mod):
    assert mod.format_bytes(1536) == "1.5 ك.ب"


def test_half_up_rounding(mod):
    assert mod.format_bytes(1280) == "1.3 ك.ب"


def test_mebibyte(mod):
    assert mod.format_bytes(1048576) == "1 م.ب"


def test_gibibyte(mod):
    assert mod.format_bytes(1073741824) == "1 ج.ب"


def test_tebibyte_boundary(mod):
    assert mod.format_bytes(1024 ** 4) == "1 ت.ب"


def test_beyond_tebi_rejected(mod):
    with pytest.raises(mod.UnitsError):
        mod.format_bytes(1024 ** 5)


def test_decimal_base(mod):
    assert mod.format_bytes(1000, True) == "1 ك.ب"
    assert mod.format_bytes(999, True) == "999 بايت"
    assert mod.format_bytes(1_500_000, True) == "1.5 م.ب"


def test_decimal_still_under_binary_window(mod):
    assert mod.format_bytes(1024, True) == "1.02 ك.ب"


def test_deterministic(mod):
    assert mod.format_bytes(123_456_789) == mod.format_bytes(123_456_789)


def test_reject_negative(mod):
    with pytest.raises(mod.UnitsError):
        mod.format_bytes(-1)


def test_reject_bool(mod):
    with pytest.raises(mod.UnitsError):
        mod.format_bytes(True)


def test_reject_non_int(mod):
    with pytest.raises(mod.UnitsError):
        mod.format_bytes(1.5)
    with pytest.raises(mod.UnitsError):
        mod.format_bytes("1024")


def test_reject_bad_flag(mod):
    with pytest.raises(mod.UnitsError):
        mod.format_bytes(1024, "decimal")


def test_error_is_value_error(mod):
    assert issubclass(mod.UnitsError, ValueError)
