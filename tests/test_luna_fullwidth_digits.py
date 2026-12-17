# -*- coding: utf-8 -*-
"""اختبارات تطبيع الأرقام كاملة العرض — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_fullwidth_digits.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_fullwidth_digits", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


_ALL_FULLWIDTH = "\uff10\uff11\uff12\uff13\uff14\uff15\uff16\uff17\uff18\uff19"


def test_three_fullwidth_digits(mod):
    assert mod.fullwidth_to_ascii("\uff11\uff12\uff13") == "123"


def test_zero_to_nine_all(mod):
    assert mod.fullwidth_to_ascii(_ALL_FULLWIDTH) == "0123456789"


def test_arabic_indic_untouched(mod):
    assert mod.fullwidth_to_ascii("\u0664\u0665") == "\u0664\u0665"


def test_letters_untouched(mod):
    assert mod.fullwidth_to_ascii("أبج") == "أبج"


def test_mixed_text(mod):
    src = "سنة \uff12\uff10\uff12\uff14"
    assert mod.fullwidth_to_ascii(src) == "سنة 2024"


def test_empty_unchanged(mod):
    assert mod.fullwidth_to_ascii("") == ""


def test_length_preserved(mod):
    src = "\uff10\uff11x\uff19"
    assert len(mod.fullwidth_to_ascii(src)) == len(src)


def test_reject_non_str(mod):
    with pytest.raises(mod.FullwidthError):
        mod.fullwidth_to_ascii(123)


def test_reject_none(mod):
    with pytest.raises(mod.FullwidthError):
        mod.fullwidth_to_ascii(None)


def test_reject_bool(mod):
    with pytest.raises(mod.FullwidthError):
        mod.fullwidth_to_ascii(True)


def test_message_mentions_text(mod):
    with pytest.raises(mod.FullwidthError) as excinfo:
        mod.fullwidth_to_ascii(1.0)
    assert "نص" in str(excinfo.value)


def test_error_is_value_error(mod):
    assert issubclass(mod.FullwidthError, ValueError)
