# -*- coding: utf-8 -*-
"""اختبارات مزيل تكرار الأسطر — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_text_dedup_lines.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_text_dedup_lines", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_duplicate_removed(mod):
    assert mod.dedup_lines("أ\nب\nأ") == "أ\nب"


def test_first_occurrence_order(mod):
    assert mod.dedup_lines("ب\nأ\nب") == "ب\nأ"


def test_empty_lines_kept(mod):
    assert mod.dedup_lines("أ\n\nأ") == "أ\n\n"


def test_all_unique_unchanged(mod):
    src = "أ\nب\nج"
    assert mod.dedup_lines(src) == src


def test_no_lines_unchanged(mod):
    assert mod.dedup_lines("سطر واحد") == "سطر واحد"


def test_empty_text_unchanged(mod):
    assert mod.dedup_lines("") == ""


def test_whitespace_duplicate_removed(mod):
    assert mod.dedup_lines("أ\nأ  ") == "أ"


def test_case_sensitive_keys(mod):
    assert mod.dedup_lines("abc\nABC") == "abc\nABC"


def test_line_count_never_grows(mod):
    src = "أ\nب\nأ\nب\nأ"
    assert len(mod.dedup_lines(src).split("\n")) <= len(src.split("\n"))


def test_mixed_empty_and_duplicates(mod):
    out = mod.dedup_lines("أ\n\nب\n\nأ")
    assert out == "أ\n\nب\n\n"


def test_reject_non_str(mod):
    with pytest.raises(mod.DedupLinesError):
        mod.dedup_lines(5)


def test_reject_none(mod):
    with pytest.raises(mod.DedupLinesError):
        mod.dedup_lines(None)


def test_reject_bool(mod):
    with pytest.raises(mod.DedupLinesError):
        mod.dedup_lines(True)


def test_error_is_value_error(mod):
    assert issubclass(mod.DedupLinesError, ValueError)
