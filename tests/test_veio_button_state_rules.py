# -*- coding: utf-8 -*-
"""اختبارات قواعد الأزرار (veio_button_state_rules) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_button_state_rules.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_button_state_rules", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_all_conditions_met(mod):
    flags = {"ملف": True, "صلاحية": True}
    assert mod.button_enabled(flags, ["ملف", "صلاحية"]) is True


def test_one_condition_false(mod):
    flags = {"ملف": True, "صلاحية": False}
    assert mod.button_enabled(flags, ["ملف", "صلاحية"]) is False


def test_missing_condition(mod):
    flags = {"ملف": True}
    assert mod.button_enabled(flags, ["ملف", "صلاحية"]) is False


def test_one_is_not_true_enough(mod):
    flags = {"ملف": 1}
    assert mod.button_enabled(flags, ["ملف"]) is False


def test_string_value_not_enough(mod):
    flags = {"ملف": "نعم"}
    assert mod.button_enabled(flags, ["ملف"]) is False


def test_empty_required_always_enabled(mod):
    assert mod.button_enabled({}, []) is True
    assert mod.button_enabled({"ملف": False}, []) is True


def test_empty_flags_with_required(mod):
    assert mod.button_enabled({}, ["ملف"]) is False


def test_single_condition(mod):
    assert mod.button_enabled({"تشغيل": True}, ["تشغيل"]) is True


def test_reject_non_dict_flags(mod):
    with pytest.raises(mod.ButtonStateError):
        mod.button_enabled([True], ["ملف"])


def test_reject_none_flags(mod):
    with pytest.raises(mod.ButtonStateError):
        mod.button_enabled(None, ["ملف"])


def test_reject_non_list_required(mod):
    with pytest.raises(mod.ButtonStateError):
        mod.button_enabled({}, "ملف")


def test_reject_non_string_key(mod):
    with pytest.raises(mod.ButtonStateError):
        mod.button_enabled({}, [5])


def test_reject_empty_key(mod):
    with pytest.raises(mod.ButtonStateError):
        mod.button_enabled({}, [""])


def test_error_is_value_error(mod):
    assert issubclass(mod.ButtonStateError, ValueError)
