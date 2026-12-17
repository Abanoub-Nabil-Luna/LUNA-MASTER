# -*- coding: utf-8 -*-
"""اختبارات قص ترقيم النهاية (luna_trailing_punct_trimmer) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_trailing_punct_trimmer.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_trailing_punct_trimmer", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_marks_set(mod):
    assert mod.TRAILING_MARKS == ("،", ".", "؟", "!")


def test_three_exclamations(mod):
    assert mod.trim_trailing_punct("تم!!!") == "تم!"


def test_two_questions(mod):
    assert mod.trim_trailing_punct("تم؟؟") == "تم؟"


def test_single_kept(mod):
    assert mod.trim_trailing_punct("تم.") == "تم."


def test_no_punct_unchanged(mod):
    assert mod.trim_trailing_punct("نص عادي") == "نص عادي"


def test_spaces_stripped(mod):
    assert mod.trim_trailing_punct("  تم  ") == "تم"


def test_spaces_then_punct(mod):
    assert mod.trim_trailing_punct("تم!!!   ") == "تم!"


def test_mixed_marks_cut_to_last(mod):
    assert mod.trim_trailing_punct("تم.؟!") == "تم!"


def test_comma_run(mod):
    assert mod.trim_trailing_punct("بسم،، الله،،،") == "بسم،، الله،"


def test_empty_text(mod):
    assert mod.trim_trailing_punct("") == ""


def test_spaces_only(mod):
    assert mod.trim_trailing_punct("   ") == ""


def test_inner_punct_untouched(mod):
    assert mod.trim_trailing_punct("أ، ب، ج") == "أ، ب، ج"


def test_reject_non_string(mod):
    with pytest.raises(mod.TrailingPunctError):
        mod.trim_trailing_punct(None)


def test_reject_int(mod):
    with pytest.raises(mod.TrailingPunctError):
        mod.trim_trailing_punct(7)


def test_error_is_value_error(mod):
    assert issubclass(mod.TrailingPunctError, ValueError)
