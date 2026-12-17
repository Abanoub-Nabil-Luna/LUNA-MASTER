# -*- coding: utf-8 -*-
"""اختبارات مصلح فراغ الفاصلة — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_comma_space_fixer.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_comma_space_fixer", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_space_before_removed(mod):
    assert mod.fix_comma_spaces("أ ، ب") == "أ، ب"


def test_space_after_added(mod):
    assert mod.fix_comma_spaces("أ،ب") == "أ، ب"


def test_run_collapsed(mod):
    assert mod.fix_comma_spaces("أ،،ب") == "أ، ب"


def test_clean_unchanged(mod):
    assert mod.fix_comma_spaces("أ، ب") == "أ، ب"


def test_no_comma_unchanged(mod):
    assert mod.fix_comma_spaces("نص عادي") == "نص عادي"


def test_empty_unchanged(mod):
    assert mod.fix_comma_spaces("") == ""


def test_comma_at_end_no_trailing_space(mod):
    assert mod.fix_comma_spaces("أ،") == "أ،"


def test_no_space_before_in_result(mod):
    out = mod.fix_comma_spaces("س1 ، س2")
    assert " ," not in out and "\u060c " not in out.replace("، ", "")


def test_arabic_comma_only(mod):
    out = mod.fix_comma_spaces("a,b ، c")
    assert out == "a,b، c"


def test_multiple_commas_all_fixed(mod):
    assert mod.fix_comma_spaces("واحد، اثنان،ثلاثة") == "واحد، اثنان، ثلاثة"


def test_reject_non_str(mod):
    with pytest.raises(mod.CommaFixError):
        mod.fix_comma_spaces(9)


def test_reject_none(mod):
    with pytest.raises(mod.CommaFixError):
        mod.fix_comma_spaces(None)


def test_reject_bool(mod):
    with pytest.raises(mod.CommaFixError):
        mod.fix_comma_spaces(True)


def test_error_is_value_error(mod):
    assert issubclass(mod.CommaFixError, ValueError)
