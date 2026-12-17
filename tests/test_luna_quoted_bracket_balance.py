# -*- coding: utf-8 -*-
"""اختبارات توازن الأقواس (luna_quoted_bracket_balance) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_quoted_bracket_balance.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_quoted_bracket_balance", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_plain_text_balanced(mod):
    assert mod.is_bracket_balanced("نص عادي بلا أقواس") is True


def test_round_balanced(mod):
    assert mod.is_bracket_balanced("قال (مرحبا)") is True


def test_square_balanced(mod):
    assert mod.is_bracket_balanced("[تم]") is True


def test_nested_round(mod):
    assert mod.is_bracket_balanced("(أ (ب) ج)") is True


def test_nested_mixed(mod):
    assert mod.is_bracket_balanced("(أ [ب] ج)") is True


def test_unclosed_round(mod):
    assert mod.is_bracket_balanced("(واحد") is False


def test_early_close_round(mod):
    assert mod.is_bracket_balanced("واحد)") is False


def test_early_close_square(mod):
    assert mod.is_bracket_balanced("بداية] نهاية") is False


def test_wrong_nesting_not_tracked(mod):
    assert mod.is_bracket_balanced("([)]") is True


def test_quoted_brackets_ignored(mod):
    assert mod.is_bracket_balanced('نص ("غيره(") سليم') is True


def test_all_in_quotes(mod):
    assert mod.is_bracket_balanced('"((( )))"') is True


def test_unbalanced_after_quotes(mod):
    assert mod.is_bracket_balanced('"نص" (واحد') is False


def test_empty_balanced(mod):
    assert mod.is_bracket_balanced("") is True


def test_just_quote_pair(mod):
    assert mod.is_bracket_balanced('""') is True


def test_reject_non_string(mod):
    with pytest.raises(mod.BracketBalanceError):
        mod.is_bracket_balanced(None)


def test_reject_int(mod):
    with pytest.raises(mod.BracketBalanceError):
        mod.is_bracket_balanced(5)


def test_error_is_value_error(mod):
    assert issubclass(mod.BracketBalanceError, ValueError)
