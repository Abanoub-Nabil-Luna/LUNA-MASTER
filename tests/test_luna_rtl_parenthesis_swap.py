# -*- coding: utf-8 -*-
"""اختبارات تبديل الأقواس (luna_rtl_parenthesis_swap) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_rtl_parenthesis_swap.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_rtl_parenthesis_swap", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_round_parens_swapped(mod):
    assert mod.swap_parens("(نص)") == ")نص("


def test_square_brackets_swapped(mod):
    assert mod.swap_parens("قائمة [أ]") == "قائمة ]أ["


def test_curly_swapped(mod):
    assert mod.swap_parens("{كود}") == "}كود{"


def test_double_swap_identity(mod):
    text = "مزيج (من) [أنواع] {مختلفة}!"
    assert mod.swap_parens(mod.swap_parens(text)) == text


def test_plain_text_untouched(mod):
    assert mod.swap_parens("نص بلا أقواس") == "نص بلا أقواس"


def test_angle_brackets_never_swapped(mod):
    assert mod.swap_parens("<html>") == "<html>"


def test_count_brackets(mod):
    counts = mod.count_brackets("(أ) [ب]")
    assert counts == {"(": 1, ")": 1, "[": 1, "]": 1, "{": 0, "}": 0}


def test_count_sum_matches(mod):
    text = "((أ)) {ب}"
    counts = mod.count_brackets(text)
    assert sum(counts.values()) == 5


def test_balanced_nested(mod):
    assert mod.parens_balanced("(())") is True


def test_balanced_simple(mod):
    assert mod.parens_balanced("(أ) و (ب)") is True


def test_unbalanced_close_first(mod):
    assert mod.parens_balanced(")(") is False


def test_unbalanced_open_remain(mod):
    assert mod.parens_balanced("(()") is False


def test_no_parens_balanced(mod):
    assert mod.parens_balanced("نص") is True


def test_reject_non_string(mod):
    with pytest.raises(mod.ParenSwapError):
        mod.swap_parens(5)
    with pytest.raises(mod.ParenSwapError):
        mod.count_brackets(None)
    with pytest.raises(mod.ParenSwapError):
        mod.parens_balanced(1.5)


def test_error_is_value_error(mod):
    assert issubclass(mod.ParenSwapError, ValueError)
