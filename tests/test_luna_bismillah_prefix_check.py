# -*- coding: utf-8 -*-
"""اختبارات فحص البسملة (luna_bismillah_prefix_check) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_bismillah_prefix_check.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_bismillah_prefix_check", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_bismillah_text(mod):
    assert mod.BISMILLAH_TEXT == "بسم الله الرحمن الرحيم"


def test_exact_match_true(mod):
    assert mod.starts_with_bismillah("بسم الله الرحمن الرحيم") is True


def test_with_suffix_true(mod):
    assert mod.starts_with_bismillah("بسم الله الرحمن الرحيم محتوى") is True


def test_leading_spaces_true(mod):
    assert mod.starts_with_bismillah("   بسم الله الرحمن الرحيم") is True


def test_other_text_false(mod):
    assert mod.starts_with_bismillah("الحمد لله") is False


def test_partial_prefix_false(mod):
    assert mod.starts_with_bismillah("بسم الله") is False


def test_empty_false(mod):
    assert mod.starts_with_bismillah("") is False


def test_bismillah_only_strip(mod):
    assert mod.strip_bismillah("بسم الله الرحمن الرحيم") == ""


def test_strip_with_content(mod):
    assert mod.strip_bismillah("بسم الله الرحمن الرحيم المحتوى") == "المحتوى"


def test_strip_without_bismillah(mod):
    assert mod.strip_bismillah("  محتوى مباشر  ") == "محتوى مباشر"


def test_strip_partial_kept(mod):
    assert mod.strip_bismillah("بسم الله") == "بسم الله"


def test_roundtrip(mod):
    text = "بسم الله الرحمن الرحيم الدرس الأول"
    assert mod.strip_bismillah(text) == "الدرس الأول"


def test_reject_non_string_starts(mod):
    with pytest.raises(mod.BismillahError):
        mod.starts_with_bismillah(None)


def test_reject_non_string_strip(mod):
    with pytest.raises(mod.BismillahError):
        mod.strip_bismillah(5)


def test_error_is_value_error(mod):
    assert issubclass(mod.BismillahError, ValueError)
