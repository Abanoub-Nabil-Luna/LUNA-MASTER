# -*- coding: utf-8 -*-
"""اختبارات حروف الأعمدة (veio_column_letter_label) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_column_letter_label.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_column_letter_label", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_zero_is_a(mod):
    assert mod.column_letter(0) == "A"


def test_first_letter(mod):
    assert mod.column_letter(0) == "A"


def test_last_single_letter(mod):
    assert mod.column_letter(25) == "Z"


def test_twenty_six_is_aa(mod):
    assert mod.column_letter(26) == "AA"


def test_twenty_seven_is_ab(mod):
    assert mod.column_letter(27) == "AB"


def test_fifty_one_is_az(mod):
    assert mod.column_letter(51) == "AZ"


def test_fifty_two_is_ba(mod):
    assert mod.column_letter(52) == "BA"


def test_max_is_zz(mod):
    assert mod.column_letter(701) == "ZZ"


def test_max_constant(mod):
    assert mod.MAX_COLUMN_INDEX == 701


def test_uppercase_only(mod):
    result = mod.column_letter(30)
    assert result == result.upper()


def test_reject_negative(mod):
    with pytest.raises(mod.ColumnLetterError):
        mod.column_letter(-1)


def test_reject_over_max(mod):
    with pytest.raises(mod.ColumnLetterError):
        mod.column_letter(702)


def test_message_mentions_range(mod):
    with pytest.raises(mod.ColumnLetterError) as excinfo:
        mod.column_letter(1000)
    assert "0..701" in str(excinfo.value)


def test_reject_bool(mod):
    with pytest.raises(mod.ColumnLetterError):
        mod.column_letter(True)


def test_reject_non_int(mod):
    with pytest.raises(mod.ColumnLetterError):
        mod.column_letter("A")


def test_error_is_value_error(mod):
    assert issubclass(mod.ColumnLetterError, ValueError)
