# -*- coding: utf-8 -*-
"""اختبارات عدّ الجمل (luna_sentence_count_ar) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_sentence_count_ar.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_sentence_count_ar", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_terminators(mod):
    assert "؟" in mod.TERMINATORS and "!" in mod.TERMINATORS and "." in mod.TERMINATORS
    assert len(mod.TERMINATORS) == 3


def test_three_sentences(mod):
    assert mod.count_sentences("أ. ب؟ ج!") == 3


def test_single_terminated(mod):
    assert mod.count_sentences("أهلاً.") == 1


def test_no_terminator_counts_one(mod):
    assert mod.count_sentences("سطر بدون نهاية") == 1


def test_only_terminators_zero(mod):
    assert mod.count_sentences("...") == 0


def test_empty_zero(mod):
    assert mod.count_sentences("") == 0


def test_spaces_only_zero(mod):
    assert mod.count_sentences("   ") == 0


def test_spaces_around_not_double_count(mod):
    assert mod.count_sentences("  أهلاً .  ") == 1


def test_question_and_exclamation(mod):
    assert mod.count_sentences("كيف الحال؟ ممتاز!") == 2


def test_long_text(mod):
    text = "جملة أولى. جملة ثانية. جملة ثالثة."
    assert mod.count_sentences(text) == 3


def test_reject_non_string(mod):
    with pytest.raises(mod.SentenceCountError):
        mod.count_sentences(None)


def test_reject_int(mod):
    with pytest.raises(mod.SentenceCountError):
        mod.count_sentences(5)


def test_error_is_value_error(mod):
    assert issubclass(mod.SentenceCountError, ValueError)
