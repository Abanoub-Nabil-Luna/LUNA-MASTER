# -*- coding: utf-8 -*-
"""اختبارات مصلح الفراغات المكررة — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_duplicate_space_fix.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_duplicate_space_fix", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_triple_space_collapsed(mod):
    assert mod.collapse_spaces("أ   ب") == "أ ب"


def test_double_space_collapsed(mod):
    assert mod.collapse_spaces("أ  ب") == "أ ب"


def test_single_space_unchanged(mod):
    assert mod.collapse_spaces("أ ب") == "أ ب"


def test_no_spaces_unchanged(mod):
    assert mod.collapse_spaces("أبجد") == "أبجد"


def test_empty_unchanged(mod):
    assert mod.collapse_spaces("") == ""


def test_newline_preserved(mod):
    assert mod.collapse_spaces("أ\nب") == "أ\nب"


def test_newline_then_spaces_collapsed(mod):
    assert mod.collapse_spaces("أ\n   ب") == "أ\n ب"


def test_tab_preserved(mod):
    assert mod.collapse_spaces("أ\t\tب") == "أ\t\tب"


def test_no_double_spaces_in_result(mod):
    for src in ("أ    ب", "أ  ب  ج", " أ ", "أ\n   ب"):
        assert "  " not in mod.collapse_spaces(src)


def test_leading_run_collapsed(mod):
    assert mod.collapse_spaces("   أ") == " أ"


def test_trailing_run_collapsed(mod):
    assert mod.collapse_spaces("أ   ") == "أ "


def test_reject_non_str(mod):
    with pytest.raises(mod.SpaceFixError):
        mod.collapse_spaces(7)


def test_reject_none(mod):
    with pytest.raises(mod.SpaceFixError):
        mod.collapse_spaces(None)


def test_reject_bool(mod):
    with pytest.raises(mod.SpaceFixError):
        mod.collapse_spaces(True)


def test_error_is_value_error(mod):
    assert issubclass(mod.SpaceFixError, ValueError)
