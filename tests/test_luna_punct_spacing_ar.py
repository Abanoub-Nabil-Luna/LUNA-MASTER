# -*- coding: utf-8 -*-
"""اختبارات تباعد الترقيم (luna_punct_spacing_ar) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_punct_spacing_ar.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_punct_spacing_ar", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_punct_chars(mod):
    assert "،" in mod.PUNCT_CHARS and "؟" in mod.PUNCT_CHARS
    assert len(mod.PUNCT_CHARS) == 6


def test_space_before_comma_removed(mod):
    assert mod.fix_spacing("كلام ، كلام") == "كلام، كلام"


def test_space_before_period_removed(mod):
    assert mod.fix_spacing("جملة . أخرى") == "جملة. أخرى"


def test_space_after_comma_single(mod):
    assert mod.fix_spacing("كلام،كلام") == "كلام، كلام"


def test_double_space_after_collapses(mod):
    assert mod.fix_spacing("كلام،  كلام") == "كلام، كلام"


def test_repeated_comma_collapses(mod):
    assert mod.fix_spacing("بسم،، الله") == "بسم، الله"


def test_question_mark_spacing(mod):
    assert mod.fix_spacing("كيف ؟ الحال") == "كيف؟ الحال"


def test_colon_spacing(mod):
    assert mod.fix_spacing("ملاحظة : نص") == "ملاحظة: نص"


def test_clean_text_unchanged(mod):
    assert mod.fix_spacing("نص سليم، بلا مشاكل.") == "نص سليم، بلا مشاكل."


def test_trailing_punct_no_trailing_space(mod):
    assert mod.fix_spacing("نهاية.") == "نهاية."


def test_has_double_true(mod):
    assert mod.has_double_punct("بسم،، الله") is True


def test_has_double_false(mod):
    assert mod.has_double_punct("بسم، الله") is False


def test_has_double_different_marks_ok(mod):
    assert mod.has_double_punct("نص،. آخر") is False


def test_empty_text(mod):
    assert mod.fix_spacing("") == ""
    assert mod.has_double_punct("") is False


def test_reject_non_string(mod):
    with pytest.raises(mod.PunctSpacingError):
        mod.fix_spacing(None)


def test_reject_non_string_has_double(mod):
    with pytest.raises(mod.PunctSpacingError):
        mod.has_double_punct(5)


def test_error_is_value_error(mod):
    assert issubclass(mod.PunctSpacingError, ValueError)
