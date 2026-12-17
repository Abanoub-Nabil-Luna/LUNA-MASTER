# -*- coding: utf-8 -*-
"""اختبارات سياسة الإزاحة (veio_indent_width_policy) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_indent_width_policy.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_indent_width_policy", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_valid_multiple_of_width(mod):
    result = mod.validate_indentation("بلا إزاحة\n    مزاحة", 4)
    assert result["ok"] is True
    assert result["offending_lines"] == {}


def test_tab_flagged(mod):
    offenders = mod.offending_lines("سليم\n\tmزاحم بجدولة", 4)
    assert offenders == {2: ["tab"]}


def test_width_mismatch_flagged(mod):
    offenders = mod.offending_lines("      ست مسافات", 4)
    assert offenders == {1: ["width"]}


def test_tab_alone_counts_tab_only(mod):
    offenders = mod.offending_lines("\t", 4)
    assert offenders == {1: ["tab"]}


def test_blank_lines_ignored(mod):
    result = mod.validate_indentation("\n   \n\t\n", 4)
    assert result["ok"] is True


def test_line_numbers_one_based(mod):
    offenders = mod.offending_lines("سليم\nسليم\n\tx", 2)
    assert list(offenders.keys()) == [3]


def test_fix_tab_becomes_spaces(mod):
    assert mod.fix_indentation("\tنص", 4) == "    نص"


def test_fix_rounds_down(mod):
    assert mod.fix_indentation("      نص", 4) == "    نص"


def test_fix_content_after_indent_untouched(mod):
    assert mod.fix_indentation("  a\tb", 2) == "  a\tb"


def test_fix_passes_validation(mod):
    messy = "\tس\n     ست مسافات\nعادي"
    fixed = mod.fix_indentation(messy, 4)
    assert mod.validate_indentation(fixed, 4)["ok"] is True


def test_empty_text(mod):
    assert mod.validate_indentation("", 4)["ok"] is True
    assert mod.fix_indentation("", 4) == ""


def test_reject_non_string(mod):
    with pytest.raises(mod.IndentPolicyError):
        mod.validate_indentation(55, 4)


def test_reject_zero_width(mod):
    with pytest.raises(mod.IndentPolicyError):
        mod.validate_indentation("نص", 0)


def test_reject_bool_width(mod):
    with pytest.raises(mod.IndentPolicyError):
        mod.fix_indentation("نص", True)


def test_error_is_value_error(mod):
    assert issubclass(mod.IndentPolicyError, ValueError)
