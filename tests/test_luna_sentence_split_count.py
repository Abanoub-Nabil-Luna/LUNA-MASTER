# -*- coding: utf-8 -*-
"""اختبارات عدّاد الجمل — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_sentence_split_count.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_sentence_split_count", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_two_sentences(mod):
    assert mod.sentence_count("أ. ب.") == 2


def test_one_sentence(mod):
    assert mod.sentence_count("جملة واحدة.") == 1


def test_no_ending_counts_one(mod):
    assert mod.sentence_count("بلا نهاية") == 1


def test_empty_zero(mod):
    assert mod.sentence_count("") == 0


def test_spaces_only_zero(mod):
    assert mod.sentence_count("   ") == 0


def test_separators_run_one(mod):
    assert mod.sentence_count("أ..؟") == 1


def test_question_arabic(mod):
    assert mod.sentence_count("كيف حالك؟ بخير.") == 2


def test_exclamation(mod):
    assert mod.sentence_count("ما أجملها!") == 1


def test_whitespace_between_kept_one(mod):
    assert mod.sentence_count("أ.   ب") == 2


def test_result_non_negative(mod):
    for t in ("", "أ.", "أ. ب. ج. د.", "؟؟؟"):
        assert mod.sentence_count(t) >= 0


def test_three_sentences(mod):
    assert mod.sentence_count("واحد. اثنان؟ ثلاثة!") == 3


def test_reject_non_str(mod):
    with pytest.raises(mod.SentenceCountError):
        mod.sentence_count(5)


def test_reject_none(mod):
    with pytest.raises(mod.SentenceCountError):
        mod.sentence_count(None)


def test_reject_bool(mod):
    with pytest.raises(mod.SentenceCountError):
        mod.sentence_count(True)


def test_error_is_value_error(mod):
    assert issubclass(mod.SentenceCountError, ValueError)
