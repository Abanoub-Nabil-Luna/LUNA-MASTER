# -*- coding: utf-8 -*-
"""اختبارات أسماء الشهور الهجرية — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_hijri_month_names.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_hijri_month_names", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_twelve_months(mod):
    assert mod.HIJRI_MONTHS_COUNT == 12
    assert len(mod.HIJRI_MONTHS) == 12


def test_first_muharram(mod):
    assert mod.hijri_month_name(1) == "محرم"


def test_ninth_ramadan(mod):
    assert mod.hijri_month_name(9) == "رمضان"


def test_twelfth_dhul_hijja(mod):
    assert mod.hijri_month_name(12) == "ذو الحجة"


def test_all_round_trip(mod):
    for m in range(1, 13):
        assert mod.hijri_month_name(m) == mod.HIJRI_MONTHS[m - 1]


def test_names_unique(mod):
    assert len(set(mod.HIJRI_MONTHS)) == 12


def test_names_non_empty(mod):
    for name in mod.HIJRI_MONTHS:
        assert isinstance(name, str) and name != ""


def test_reject_zero(mod):
    with pytest.raises(mod.HijriMonthError):
        mod.hijri_month_name(0)


def test_reject_thirteen(mod):
    with pytest.raises(mod.HijriMonthError):
        mod.hijri_month_name(13)


def test_reject_negative(mod):
    with pytest.raises(mod.HijriMonthError):
        mod.hijri_month_name(-3)


def test_reject_bool(mod):
    with pytest.raises(mod.HijriMonthError):
        mod.hijri_month_name(True)


def test_reject_float(mod):
    with pytest.raises(mod.HijriMonthError):
        mod.hijri_month_name(6.0)


def test_error_is_value_error(mod):
    assert issubclass(mod.HijriMonthError, ValueError)
