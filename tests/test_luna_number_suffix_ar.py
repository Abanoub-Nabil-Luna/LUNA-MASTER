# -*- coding: utf-8 -*-
"""اختبارات الأرقام الترتيبية (luna_number_suffix_ar) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_number_suffix_ar.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_number_suffix_ar", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_twelve_entries(mod):
    assert len(mod.ORDINALS_AR) == 12


def test_first(mod):
    assert mod.ordinal_ar(1) == "الأول"


def test_second(mod):
    assert mod.ordinal_ar(2) == "الثاني"


def test_tenth(mod):
    assert mod.ordinal_ar(10) == "العاشر"


def test_eleven_compound(mod):
    assert mod.ordinal_ar(11) == "الحادي عشر"


def test_twelve_compound(mod):
    assert mod.ordinal_ar(12) == "الثاني عشر"


def test_supported_range(mod):
    for number in range(1, 13):
        assert mod.is_supported_ordinal(number) is True


def test_unsupported_outside(mod):
    assert mod.is_supported_ordinal(0) is False
    assert mod.is_supported_ordinal(13) is False
    assert mod.is_supported_ordinal(-5) is False


def test_reject_zero(mod):
    with pytest.raises(mod.OrdinalError):
        mod.ordinal_ar(0)


def test_reject_thirteen(mod):
    with pytest.raises(mod.OrdinalError):
        mod.ordinal_ar(13)


def test_message_mentions_range(mod):
    with pytest.raises(mod.OrdinalError) as excinfo:
        mod.ordinal_ar(20)
    assert "1..12" in str(excinfo.value)


def test_reject_bool(mod):
    with pytest.raises(mod.OrdinalError):
        mod.ordinal_ar(True)


def test_reject_non_int(mod):
    with pytest.raises(mod.OrdinalError):
        mod.ordinal_ar("3")


def test_error_is_value_error(mod):
    assert issubclass(mod.OrdinalError, ValueError)
