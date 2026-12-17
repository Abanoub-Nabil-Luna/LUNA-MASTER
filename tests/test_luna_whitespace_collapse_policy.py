# -*- coding: utf-8 -*-
"""اختبارات ضغط المسافات (luna_whitespace_collapse_policy) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_whitespace_collapse_policy.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_whitespace_collapse_policy", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_inner_spaces_collapsed(mod):
    assert mod.collapse_spaces("أ   ب") == "أ ب"


def test_inner_tabs_collapsed(mod):
    assert mod.collapse_spaces("أ\t\tب") == "أ ب"


def test_mixed_run_single_space(mod):
    assert mod.collapse_spaces("أ \t ب") == "أ ب"


def test_leading_indent_preserved(mod):
    assert mod.collapse_spaces("    نص   داخلي") == "    نص داخلي"


def test_trailing_run_collapsed(mod):
    assert mod.collapse_spaces("نص   ") == "نص "


def test_multiline_each_line_separately(mod):
    assert mod.collapse_spaces("أ  ب\n  ج   د") == "أ ب\n  ج د"


def test_line_count_unchanged(mod):
    original = "أ\n\nب"
    assert mod.collapse_spaces(original).count("\n") == original.count("\n")


def test_idempotent(mod):
    once = mod.collapse_spaces("أ   ب\n  ج\tد")
    assert mod.collapse_spaces(once) == once


def test_stats_counts(mod):
    stats = mod.collapse_with_stats("أ   ب\nج\t\t\tد")
    assert stats["text"] == "أ ب\nج د"
    assert stats["runs_collapsed"] == 2
    assert stats["chars_removed"] == 4


def test_stats_clean_text_zero(mod):
    stats = mod.collapse_with_stats("نص نظيف")
    assert stats["runs_collapsed"] == 1 and stats["chars_removed"] == 0
    assert mod.collapse_with_stats("نص")[  "chars_removed"] == 0


def test_is_collapsed_true_false(mod):
    assert mod.is_collapsed("أ ب") is True
    assert mod.is_collapsed("أ   ب") is False


def test_empty_text(mod):
    assert mod.collapse_spaces("") == ""
    assert mod.is_collapsed("") is True


def test_reject_non_string(mod):
    with pytest.raises(mod.WhitespaceError):
        mod.collapse_spaces(4)
    with pytest.raises(mod.WhitespaceError):
        mod.collapse_with_stats(None)


def test_error_is_value_error(mod):
    assert issubclass(mod.WhitespaceError, ValueError)
