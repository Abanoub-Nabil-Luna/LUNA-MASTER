# -*- coding: utf-8 -*-
"""اختبارات توحيد علامات القوائم (luna_list_marker_normalizer) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_list_marker_normalizer.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_list_marker_normalizer", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_star_normalized(mod):
    assert mod.normalize_list_lines("* بند") == "- بند"


def test_bullet_normalized(mod):
    assert mod.normalize_list_lines("• بند") == "- بند"


def test_en_dash_normalized(mod):
    assert mod.normalize_list_lines("– بند") == "- بند"


def test_dash_already_canonical(mod):
    assert mod.normalize_list_lines("- بند") == "- بند"


def test_nested_indent_preserved(mod):
    assert mod.normalize_list_lines("  • فرعي") == "  - فرعي"


def test_tab_indent_becomes_two_spaces(mod):
    assert mod.normalize_list_lines("\t* فرعي") == "  - فرعي"


def test_plain_line_untouched(mod):
    assert mod.normalize_list_lines("نص عادي") == "نص عادي"


def test_numbered_line_untouched(mod):
    assert mod.normalize_list_lines("1. بند رقمي") == "1. بند رقمي"


def test_marker_without_space_untouched(mod):
    assert mod.normalize_list_lines("-بند") == "-بند"


def test_item_text_untouched(mod):
    assert mod.normalize_list_lines("* مهم **جدًا**") == "- مهم **جدًا**"


def test_idempotent(mod):
    once = mod.normalize_list_lines("* أ\n• ب\n  – ج")
    assert mod.normalize_list_lines(once) == once


def test_is_list_line_rules(mod):
    assert mod.is_list_line("* بند") is True
    assert mod.is_list_line("  - فرعي") is True
    assert mod.is_list_line("كلمة") is False
    assert mod.is_list_line("*بلا مسافة") is False


def test_count_top_and_nested(mod):
    counts = mod.count_list_lines("* أ\n* ب\n  - ج\nنص")
    assert counts == {"top": 2, "nested": 1}


def test_empty_text(mod):
    assert mod.normalize_list_lines("") == ""
    assert mod.count_list_lines("") == {"top": 0, "nested": 0}


def test_reject_non_string(mod):
    with pytest.raises(mod.ListMarkerError):
        mod.normalize_list_lines(3)
    with pytest.raises(mod.ListMarkerError):
        mod.count_list_lines(None)


def test_error_is_value_error(mod):
    assert issubclass(mod.ListMarkerError, ValueError)
