# -*- coding: utf-8 -*-
"""اختبارات ملخص الأسطر الفارغة (veio_multiline_blank_summary) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_multiline_blank_summary.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_multiline_blank_summary", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_summary_mixed(mod):
    result = mod.blank_summary(["أ", "", "  ", "ب"])
    assert result == {"total": 4, "blank": 2, "nonblank": 2}


def test_summary_all_blank(mod):
    result = mod.blank_summary(["", "   "])
    assert result == {"total": 2, "blank": 2, "nonblank": 0}


def test_summary_none_blank(mod):
    result = mod.blank_summary(["أ", "ب"])
    assert result == {"total": 2, "blank": 0, "nonblank": 2}


def test_summary_empty_list(mod):
    result = mod.blank_summary([])
    assert result == {"total": 0, "blank": 0, "nonblank": 0}


def test_summary_parts_sum(mod):
    lines = ["أ", "", "  ", "ب", "   ", "ج"]
    result = mod.blank_summary(lines)
    assert result["blank"] + result["nonblank"] == result["total"]


def test_summary_tabs_count_blank(mod):
    result = mod.blank_summary(["\t"])
    assert result["blank"] == 1


def test_first_nonblank_basic(mod):
    assert mod.first_nonblank_index(["", "  ", "أ"]) == 2


def test_first_nonblank_at_start(mod):
    assert mod.first_nonblank_index(["أ", "ب"]) == 0


def test_first_nonblank_none(mod):
    assert mod.first_nonblank_index(["", "   "]) == -1


def test_first_nonblank_empty_list(mod):
    assert mod.first_nonblank_index([]) == -1


def test_first_nonblank_skips_tabs(mod):
    assert mod.first_nonblank_index(["\t", "أ"]) == 1


def test_original_not_mutated(mod):
    lines = ["", "أ"]
    mod.blank_summary(lines)
    mod.first_nonblank_index(lines)
    assert lines == ["", "أ"]


def test_reject_non_list_summary(mod):
    with pytest.raises(mod.BlankSummaryError):
        mod.blank_summary("أسطر")


def test_reject_non_string_line_summary(mod):
    with pytest.raises(mod.BlankSummaryError):
        mod.blank_summary(["أ", 5])


def test_reject_non_list_index(mod):
    with pytest.raises(mod.BlankSummaryError):
        mod.first_nonblank_index(None)


def test_error_is_value_error(mod):
    assert issubclass(mod.BlankSummaryError, ValueError)
