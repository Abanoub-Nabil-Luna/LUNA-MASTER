# -*- coding: utf-8 -*-
"""اختبارات خريطة الألقاب (luna_abbrev_title_map) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_abbrev_title_map.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_abbrev_title_map", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_map_size(mod):
    assert len(mod.TITLE_MAP) == 4


def test_doctor_full(mod):
    assert mod.full_title("د.") == "دكتور"


def test_engineer_full(mod):
    assert mod.full_title("م.") == "مهندس"


def test_professor_full(mod):
    assert mod.full_title("أ.د.") == "أستاذ دكتور"


def test_teacher_full(mod):
    assert mod.full_title("الأستاذ") == "أستاذ"


def test_unknown_full_none(mod):
    assert mod.full_title("بروفيسور") is None


def test_doctor_address(mod):
    assert mod.address_form("د.") == "سيادة الدكتور"


def test_engineer_address(mod):
    assert mod.address_form("م.") == "سيادة المهندس"


def test_professor_address(mod):
    assert mod.address_form("أ.د.") == "سيادة الأستاذ الدكتور"


def test_unknown_address_none(mod):
    assert mod.address_form("كابتن") is None


def test_strip_applied(mod):
    assert mod.full_title("  د.  ") == "دكتور"


def test_empty_none(mod):
    assert mod.full_title("") is None
    assert mod.address_form("") is None


def test_case_sensitive_no_mutation(mod):
    assert mod.full_title("D.") is None


def test_reject_non_string_full(mod):
    with pytest.raises(mod.AbbrevTitleError):
        mod.full_title(5)


def test_reject_non_string_address(mod):
    with pytest.raises(mod.AbbrevTitleError):
        mod.address_form(None)


def test_error_is_value_error(mod):
    assert issubclass(mod.AbbrevTitleError, ValueError)
