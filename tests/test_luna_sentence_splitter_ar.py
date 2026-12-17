# -*- coding: utf-8 -*-
"""اختبارات قاطع الجمل العربية (luna_sentence_splitter_ar) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_sentence_splitter_ar.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_sentence_splitter_ar", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_two_sentences_with_dot(mod):
    assert mod.split_sentences("أهلاً. كيف حالك؟") == ["أهلاً.", "كيف حالك؟"]


def test_question_and_exclamation(mod):
    assert mod.split_sentences("سؤال؟ جواب!") == ["سؤال؟", "جواب!"]


def test_ellipsis_ends_sentence(mod):
    assert mod.split_sentences("انتظر… ثم تابع.") == ["انتظر…", "ثم تابع."]


def test_decimal_not_split(mod):
    assert mod.split_sentences("الوزن 3.5 كجم") == ["الوزن 3.5 كجم"]


def test_comma_never_splits(mod):
    assert mod.split_sentences("أ، ب، ج") == ["أ، ب، ج"]


def test_tail_without_ender_kept(mod):
    assert mod.split_sentences("واحد. اثنان") == ["واحد.", "اثنان"]


def test_ender_at_text_end(mod):
    assert mod.split_sentences("انتهى!") == ["انتهى!"]


def test_extra_spaces_trimmed(mod):
    result = mod.split_sentences("   أولاً.    ثانياً.   ")
    assert result == ["أولاً.", "ثانياً."]


def test_multiple_spaces_between(mod):
    assert mod.split_sentences("أ.   ب؟") == ["أ.", "ب؟"]


def test_empty_text_empty_list(mod):
    assert mod.split_sentences("") == []


def test_whitespace_only_empty_list(mod):
    assert mod.split_sentences("   \n\t ") == []


def test_count_matches_split(mod):
    text = "جملة أولى. ثانية؟ ثالثة! رابعة بدون نهاية"
    assert mod.count_sentences(text) == len(mod.split_sentences(text))
    assert mod.count_sentences(text) == 4


def test_no_empty_sentences(mod):
    for sentence in mod.split_sentences("أ. ب. . ج."):
        assert sentence != ""


def test_reject_non_string(mod):
    with pytest.raises(mod.SentenceError):
        mod.split_sentences(11)
    with pytest.raises(mod.SentenceError):
        mod.count_sentences(None)


def test_error_is_value_error(mod):
    assert issubclass(mod.SentenceError, ValueError)
