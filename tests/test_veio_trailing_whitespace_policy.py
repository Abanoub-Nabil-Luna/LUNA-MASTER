# -*- coding: utf-8 -*-
"""اختبارات المسافات الطرفية (veio_trailing_whitespace_policy) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_trailing_whitespace_policy.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_trailing_whitespace_policy", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_finds_trailing_spaces(mod):
    assert mod.find_trailing_lines("سليم\nمصاب \nسليم") == [2]


def test_finds_trailing_tabs(mod):
    assert mod.find_trailing_lines("أول\t\nثانٍ") == [1]


def test_whitespace_only_line_counts(mod):
    assert mod.find_trailing_lines("سليم\n   \n") == [2]


def test_clean_text_empty_list(mod):
    assert mod.find_trailing_lines("نظيف\nتمامًا") == []


def test_strip_removes_trailing(mod):
    assert mod.strip_trailing("أ \nب\t\nج") == "أ\nب\nج"


def test_strip_keeps_inner_whitespace(mod):
    assert mod.strip_trailing("كلمتان  متجاورتان") == "كلمتان  متجاورتان"


def test_strip_preserves_line_count(mod):
    original = "أ \n\nب  "
    assert mod.strip_trailing(original).count("\n") == original.count("\n")


def test_strip_idempotent(mod):
    once = mod.strip_trailing("أ \nب\t")
    assert mod.strip_trailing(once) == once


def test_stats_offending_and_longest(mod):
    stats = mod.strip_with_stats("أ   \nب\t\t\t\t\nج")
    assert stats["offending"] == 2
    assert stats["longest_run"] == 4
    assert stats["text"] == "أ\nب\nج"


def test_stats_clean_text(mod):
    stats = mod.strip_with_stats("نظيف")
    assert stats["offending"] == 0
    assert stats["longest_run"] == 0


def test_empty_text(mod):
    assert mod.find_trailing_lines("") == []
    assert mod.strip_trailing("") == ""


def test_reject_non_string(mod):
    with pytest.raises(mod.TrailingWsError):
        mod.strip_trailing(99)
    with pytest.raises(mod.TrailingWsError):
        mod.find_trailing_lines(None)


def test_error_is_value_error(mod):
    assert issubclass(mod.TrailingWsError, ValueError)
