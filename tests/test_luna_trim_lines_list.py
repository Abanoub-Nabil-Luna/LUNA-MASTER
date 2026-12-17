# -*- coding: utf-8 -*-
"""اختبارات اقتطاع الأسطر (luna_trim_lines_list) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_trim_lines_list.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_trim_lines_list", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_trim_basic(mod):
    assert mod.trim_lines(["  أ  ", "ب"]) == ["أ", "ب"]


def test_trim_keeps_empty_lines(mod):
    assert mod.trim_lines(["أ", "", "  "]) == ["أ", "", ""]


def test_trim_count_preserved(mod):
    lines = ["  أ ", "", " ب"]
    result = mod.trim_lines(lines)
    assert len(result) == len(lines)


def test_trim_clean_unchanged(mod):
    assert mod.trim_lines(["أ", "ب"]) == ["أ", "ب"]


def test_trim_empty_list(mod):
    assert mod.trim_lines([]) == []


def test_trim_tabs_and_newlines(mod):
    assert mod.trim_lines(["\tأ\n"]) == ["أ"]


def test_drop_blanks(mod):
    assert mod.drop_blank_lines(["  أ  ", "   ", "ب"]) == ["أ", "ب"]


def test_drop_all_blank(mod):
    assert mod.drop_blank_lines(["", "   "]) == []


def test_drop_keeps_order(mod):
    assert mod.drop_blank_lines(["ب", "أ"]) == ["ب", "أ"]


def test_drop_empty_list(mod):
    assert mod.drop_blank_lines([]) == []


def test_original_not_mutated(mod):
    lines = ["  أ  "]
    mod.trim_lines(lines)
    assert lines == ["  أ  "]


def test_reject_non_list_trim(mod):
    with pytest.raises(mod.TrimLinesError):
        mod.trim_lines("نص")


def test_reject_non_string_line(mod):
    with pytest.raises(mod.TrimLinesError):
        mod.trim_lines(["أ", 5])


def test_reject_non_list_drop(mod):
    with pytest.raises(mod.TrimLinesError):
        mod.drop_blank_lines(None)


def test_error_is_value_error(mod):
    assert issubclass(mod.TrimLinesError, ValueError)
