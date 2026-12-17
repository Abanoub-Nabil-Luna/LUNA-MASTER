# -*- coding: utf-8 -*-
"""اختبارات تحويل الحرارة (veio_temp_unit_convert) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_temp_unit_convert.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_temp_unit_convert", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_directions(mod):
    assert mod.DIRECTIONS == ("c_to_f", "f_to_c")


def test_boiling_c_to_f(mod):
    assert mod.convert_temp(100, "c_to_f") == 212.0


def test_freezing_c_to_f(mod):
    assert mod.convert_temp(0, "c_to_f") == 32.0


def test_freezing_f_to_c(mod):
    assert mod.convert_temp(32, "f_to_c") == 0.0


def test_body_temp_c_to_f(mod):
    assert mod.convert_temp(37, "c_to_f") == 98.6


def test_body_temp_f_to_c(mod):
    assert mod.convert_temp(98.6, "f_to_c") == 37.0


def test_negative_c_to_f(mod):
    assert mod.convert_temp(-40, "c_to_f") == -40.0


def test_negative_f_to_c(mod):
    assert mod.convert_temp(-40, "f_to_c") == -40.0


def test_rounding_two_decimals(mod):
    assert mod.convert_temp(36.6, "c_to_f") == round(36.6 * 9 / 5 + 32, 2)


def test_rtl_directions_constant(mod):
    assert len(mod.DIRECTIONS) == 2


def test_reject_unknown_direction(mod):
    with pytest.raises(mod.TempConvertError):
        mod.convert_temp(25, "c_to_k")


def test_message_mentions_directions(mod):
    with pytest.raises(mod.TempConvertError) as excinfo:
        mod.convert_temp(25, "k")
    assert "c_to_f" in str(excinfo.value)


def test_reject_bool(mod):
    with pytest.raises(mod.TempConvertError):
        mod.convert_temp(True, "c_to_f")


def test_reject_non_number(mod):
    with pytest.raises(mod.TempConvertError):
        mod.convert_temp("25", "c_to_f")


def test_error_is_value_error(mod):
    assert issubclass(mod.TempConvertError, ValueError)
