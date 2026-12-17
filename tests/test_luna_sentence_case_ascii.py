# -*- coding: utf-8 -*-
"""اختبارات luna_sentence_case_ascii — عقد حالة الجُمل محفوظ بالكامل."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_sentence_case_ascii.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_sentence_case_ascii", _MODULE_PATH)
    assert spec is not None and spec.loader is not None
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_basic_sentence(mod):
    assert mod.to_sentence_case_ascii("hello world") == "Hello world"


def test_forces_rest_lowercase(mod):
    assert mod.to_sentence_case_ascii("hELLO wORLD.") == "Hello world."


def test_acronym_preserved(mod):
    assert mod.to_sentence_case_ascii("LUNA is ready") == "LUNA is ready"


def test_acronym_mid_sentence(mod):
    assert mod.to_sentence_case_ascii("the USB PORT works") == "The USB PORT works"


def test_single_capital_lowered(mod):
    assert mod.to_sentence_case_ascii("I think so") == "I think so"


def test_multi_sentence(mod):
    src = "first one. SECOND one! third one? done"
    assert mod.to_sentence_case_ascii(src) == "First one. Second one! Third one? Done"


def test_punctuation_wrap(mod):
    assert mod.to_sentence_case_ascii("(note) LUNA v2.") == "(Note) LUNA v2."


def test_arabic_untouched(mod):
    src = "تحديث لونا."
    assert mod.to_sentence_case_ascii(src) == src


def test_empty_and_spaces(mod):
    assert mod.to_sentence_case_ascii("") == ""
    assert mod.to_sentence_case_ascii("  \t ") == "  \t "


def test_whitespace_between_sentences(mod):
    src = "one.  two.\n\nthree."
    assert mod.to_sentence_case_ascii(src) == "One.  Two.\n\nThree."


def test_sentence_count(mod):
    assert mod.sentence_count("a. b! c? d") == 4
    assert mod.sentence_count("only one") == 1
    assert mod.sentence_count("   ") == 0


def test_type_error_arabic(mod):
    with pytest.raises(mod.SentenceCaseAsciiError) as ei:
        mod.to_sentence_case_ascii(None)
    assert "نصًا" in str(ei.value)
