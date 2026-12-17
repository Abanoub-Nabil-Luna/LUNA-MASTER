# -*- coding: utf-8 -*-
"""اختبارات أسماء الترقيم (luna_arabic_punct_names) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_arabic_punct_names.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_arabic_punct_names", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_table_size(mod):
    assert len(mod.PUNCT_NAMES) == 6


def test_comma_name(mod):
    assert mod.name_for_mark("،") == "فاصلة"


def test_question_name(mod):
    assert mod.name_for_mark("؟") == "استفهام"


def test_semicolon_name(mod):
    assert mod.name_for_mark("؛") == "فاصلة منقوطة"


def test_unknown_mark_none(mod):
    assert mod.name_for_mark("-") is None


def test_double_mark_none(mod):
    assert mod.name_for_mark("؟؟") is None


def test_empty_mark_none(mod):
    assert mod.name_for_mark("") is None


def test_name_to_mark_roundtrip(mod):
    for mark, label in mod.PUNCT_NAMES.items():
        assert mod.mark_for_name(label) == mark


def test_mark_for_name_unknown(mod):
    assert mod.mark_for_name("شرطة") is None


def test_mark_for_name_strips(mod):
    assert mod.mark_for_name("  تعجب  ") == "!"


def test_mark_for_name_empty(mod):
    assert mod.mark_for_name("   ") is None


def test_reject_non_string_name(mod):
    with pytest.raises(mod.PunctNamesError):
        mod.name_for_mark(5)


def test_reject_non_string_mark_lookup(mod):
    with pytest.raises(mod.PunctNamesError):
        mod.mark_for_name(None)


def test_error_is_value_error(mod):
    assert issubclass(mod.PunctNamesError, ValueError)
