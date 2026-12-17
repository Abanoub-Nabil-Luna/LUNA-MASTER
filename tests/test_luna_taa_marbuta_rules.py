# -*- coding: utf-8 -*-
"""اختبارات التاء المربوطة (luna_taa_marbuta_rules) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_taa_marbuta_rules.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_taa_marbuta_rules", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_char_values(mod):
    assert mod.TAA_MARBUTA == "ة"
    assert mod.HAA == "ه"


def test_school(mod):
    assert mod.strip_taa_marbuta("مدرسة") == "مدرسه"


def test_tree(mod):
    assert mod.strip_taa_marbuta("شجرة") == "شجره"


def test_masculine_unchanged(mod):
    assert mod.strip_taa_marbuta("كتاب") == "كتاب"


def test_single_taa(mod):
    assert mod.strip_taa_marbuta("ة") == "ه"


def test_empty_unchanged(mod):
    assert mod.strip_taa_marbuta("") == ""


def test_feminine_true(mod):
    assert mod.is_feminine_ending("شجرة") is True


def test_feminine_false(mod):
    assert mod.is_feminine_ending("كتاب") is False


def test_feminine_empty_false(mod):
    assert mod.is_feminine_ending("") is False


def test_only_middle_taa_untouched(mod):
    assert mod.strip_taa_marbuta("مexcelةكتاب") == "مexcelةكتاب"


def test_reject_non_string_strip(mod):
    with pytest.raises(mod.TaaMarbutaError):
        mod.strip_taa_marbuta(None)


def test_reject_non_string_check(mod):
    with pytest.raises(mod.TaaMarbutaError):
        mod.is_feminine_ending(5)


def test_error_is_value_error(mod):
    assert issubclass(mod.TaaMarbutaError, ValueError)
