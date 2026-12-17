# -*- coding: utf-8 -*-
"""اختبارات مصلح بادئة الفقرات — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_paragraph_indent_fix.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_paragraph_indent_fix", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_spaces_leading_removed(mod):
    assert mod.strip_leading_indent("أ\n  ب") == "أ\nب"


def test_tab_leading_removed(mod):
    assert mod.strip_leading_indent("أ\n\tج") == "أ\nج"


def test_clean_text_unchanged(mod):
    assert mod.strip_leading_indent("أ\nب") == "أ\nب"


def test_empty_line_kept(mod):
    assert mod.strip_leading_indent("أ\n\nب") == "أ\n\nب"


def test_line_count_preserved(mod):
    src = "أ\n  ب\n\t\nج"
    assert mod.strip_leading_indent(src).count("\n") == src.count("\n")


def test_no_leading_spaces_in_result(mod):
    out = mod.strip_leading_indent("أ\n   ب\n\tج")
    for line in out.split("\n"):
        assert not line.startswith(" ") and not line.startswith("\t")


def test_trailing_spaces_kept(mod):
    assert mod.strip_leading_indent("أ \nب") == "أ \nب"


def test_single_line(mod):
    assert mod.strip_leading_indent("   نص") == "نص"


def test_empty_unchanged(mod):
    assert mod.strip_leading_indent("") == ""


def test_mixed_space_tab(mod):
    assert mod.strip_leading_indent(" \t نص") == "نص"


def test_reject_non_str(mod):
    with pytest.raises(mod.IndentFixError):
        mod.strip_leading_indent(3)


def test_reject_none(mod):
    with pytest.raises(mod.IndentFixError):
        mod.strip_leading_indent(None)


def test_reject_bool(mod):
    with pytest.raises(mod.IndentFixError):
        mod.strip_leading_indent(True)


def test_error_is_value_error(mod):
    assert issubclass(mod.IndentFixError, ValueError)
