# -*- coding: utf-8 -*-
"""اختبارات مضغوط الأسطر الفارغة (luna_blank_line_compactor) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_blank_line_compactor.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_blank_line_compactor", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_four_blanks_to_two(mod):
    text = "فكرة\n\n\n\n\nأخرى"
    assert mod.compact_blank_lines(text) == "فكرة\n\n\nأخرى"


def test_single_blank_untouched(mod):
    assert mod.compact_blank_lines("أ\n\nب") == "أ\n\nب"


def test_zero_limit_removes_all_blanks(mod):
    text = "أ\n\nب\n\nج"
    assert mod.compact_blank_lines(text, 0) == "أ\nب\nج"


def test_one_limit_keeps_one(mod):
    text = "أ\n\n\n\nب"
    assert mod.compact_blank_lines(text, 1) == "أ\n\nب"


def test_whitespace_only_counts_blank(mod):
    text = "أ\n   \n\t\nب"
    assert mod.compact_blank_lines(text, 0) == "أ\nب"


def test_no_blanks_unchanged(mod):
    assert mod.compact_blank_lines("أ\nب\nج") == "أ\nب\nج"


def test_leading_blanks_also_compacted(mod):
    text = "\n\n\n\nبداية"
    assert mod.compact_blank_lines(text, 1) == "\n\nبداية"


def test_idempotent(mod):
    once = mod.compact_blank_lines("أ\n\n\n\nب", 2)
    assert mod.compact_blank_lines(once, 2) == once


def test_stats_removed(mod):
    stats = mod.compact_with_stats("أ\n\n\n\nب", 1)
    assert stats["removed"] == 2
    assert stats["text"] == "أ\n\nب"


def test_stats_no_change_zero_removed(mod):
    assert mod.compact_with_stats("أ\nب")["removed"] == 0


def test_is_compacted_true_false(mod):
    assert mod.is_compacted("أ\n\nب") is True
    assert mod.is_compacted("أ\n\n\n\nب") is False


def test_empty_text(mod):
    assert mod.compact_blank_lines("") == ""
    assert mod.compact_with_stats("")["removed"] == 0


def test_reject_negative_limit(mod):
    with pytest.raises(mod.BlankLineError):
        mod.compact_blank_lines("نص", -1)


def test_reject_bool_limit(mod):
    with pytest.raises(mod.BlankLineError):
        mod.compact_blank_lines("نص", True)


def test_reject_non_string(mod):
    with pytest.raises(mod.BlankLineError):
        mod.compact_blank_lines(9)


def test_error_is_value_error(mod):
    assert issubclass(mod.BlankLineError, ValueError)
