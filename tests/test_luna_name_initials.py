# -*- coding: utf-8 -*-
"""اختبارات أوائل الأسماء (luna_name_initials) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_name_initials.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_name_initials", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_three_names(mod):
    assert mod.name_initials("أحمد محمد صالح") == "أ. م. ص"


def test_single_name(mod):
    assert mod.name_initials("أحمد") == "أ."


def test_two_names(mod):
    assert mod.name_initials("أحمد محمد") == "أ. م."


def test_default_cap_three(mod):
    assert mod.name_initials("أحمد محمد صالح علي") == "أ. م. ص"


def test_custom_cap_two(mod):
    assert mod.name_initials("أحمد محمد صالح", 2) == "أ. م."


def test_extra_spaces_collapsed(mod):
    assert mod.name_initials("  أحمد   محمد  ") == "أ. م."


def test_cap_one(mod):
    assert mod.name_initials("أحمد محمد", 1) == "أ."


def test_default_constant(mod):
    assert mod.DEFAULT_MAX_INITIALS == 3


def test_dots_attached(mod):
    result = mod.name_initials("أحمد محمد")
    for part in result.split(" "):
        assert part.endswith(".")


def test_reject_empty_name(mod):
    with pytest.raises(mod.InitialsError):
        mod.name_initials("   ")


def test_reject_zero_cap(mod):
    with pytest.raises(mod.InitialsError):
        mod.name_initials("أحمد", 0)


def test_reject_bool_cap(mod):
    with pytest.raises(mod.InitialsError):
        mod.name_initials("أحمد", True)


def test_reject_non_string_name(mod):
    with pytest.raises(mod.InitialsError):
        mod.name_initials(None)


def test_error_is_value_error(mod):
    assert issubclass(mod.InitialsError, ValueError)
