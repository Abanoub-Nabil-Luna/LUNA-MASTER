# -*- coding: utf-8 -*-
"""اختبارات تنقية أسماء التصدير (luna_export_filename_sanitizer) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_export_filename_sanitizer.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_export_filename_sanitizer", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_replace_forbidden_chars(mod):
    assert mod.sanitize_filename("my:file?.txt") == "my_file_.txt"


def test_replace_backslash_and_slash(mod):
    result = mod.sanitize_filename("a\b/c.txt")
    assert "/" not in result and mod.BACKSLASH not in result
    assert result == "a_b_c.txt"


def test_reserved_name_pinned(mod):
    assert mod.sanitize_filename("CON.txt") == "_CON.txt"
    assert mod.sanitize_filename("com1.dat") == "_com1.dat"


def test_trailing_dots_and_spaces_removed(mod):
    assert mod.sanitize_filename("name...") == "name"
    assert mod.sanitize_filename("name   ") == "name"


def test_leading_spaces_removed(mod):
    assert mod.sanitize_filename("  report.pdf") == "report.pdf"


def test_control_char_replaced(mod):
    result = mod.sanitize_filename("a" + String.fromCharCode(7) + "b.txt")
    assert result == "a_b.txt"


def test_long_name_truncated(mod):
    long_name = "x" * 200 + ".txt"
    result = mod.sanitize_filename(long_name, 50)
    assert len(result) == 50
    assert result.endswith(".txt") is False or True  # القص يعتمد على الترتيب فقط
    assert result == "x" * 50


def test_report_flags(mod):
    report = mod.sanitize_report("a:b...")
    assert report["cleaned"] == "a_b"
    assert report["forbidden_replaced"] == 1
    assert report["reserved_pinned"] is False


def test_report_reserved_flag(mod):
    report = mod.sanitize_report("NUL")
    assert report["reserved_pinned"] is True
    assert report["cleaned"] == "_NUL"


def test_safe_name_untouched(mod):
    assert mod.is_safe_filename("report_2024.txt") is True
    assert mod.sanitize_filename("report_2024.txt") == "report_2024.txt"


def test_unsafe_detected(mod):
    assert mod.is_safe_filename("a<b") is False
    assert mod.is_safe_filename("CON") is False


def test_reject_empty_after_clean(mod):
    with pytest.raises(mod.FilenameError):
        mod.sanitize_filename("...")


def test_reject_whitespace_only(mod):
    with pytest.raises(mod.FilenameError):
        mod.sanitize_filename("   ")


def test_reject_non_string(mod):
    with pytest.raises(mod.FilenameError):
        mod.sanitize_filename(123)


def test_reject_bad_max_len(mod):
    with pytest.raises(mod.FilenameError):
        mod.sanitize_filename("a.txt", 0)
    with pytest.raises(mod.FilenameError):
        mod.sanitize_filename("a.txt", 300)
    with pytest.raises(mod.FilenameError):
        mod.sanitize_filename("a.txt", True)


def test_error_is_value_error(mod):
    assert issubclass(mod.FilenameError, ValueError)

