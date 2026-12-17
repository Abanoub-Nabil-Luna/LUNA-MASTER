# -*- coding: utf-8 -*-
"""اختبارات تطبيع نقاط الاختصار (luna_abbreviation_dots) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_abbreviation_dots.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_abbreviation_dots", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_three_dots_collapse(mod):
    assert mod.normalize_ellipsis("انتظر...") == "انتظر…"


def test_four_dots_collapse(mod):
    assert mod.normalize_ellipsis("انتظر....") == "انتظر…"


def test_ten_dots_collapse(mod):
    assert mod.normalize_ellipsis("x" + "." * 10) == "x…"


def test_two_dots_kept(mod):
    assert mod.normalize_ellipsis("ا..") == "ا.."


def test_one_dot_kept(mod):
    assert mod.normalize_ellipsis("نهاية.") == "نهاية."


def test_existing_ellipsis_kept(mod):
    assert mod.normalize_ellipsis("انتظر…") == "انتظر…"


def test_multiple_runs(mod):
    assert mod.normalize_ellipsis("أ... ب... ج...") == "أ… ب… ج…"


def test_mid_sentence(mod):
    assert mod.normalize_ellipsis("بسم... الله") == "بسم… الله"


def test_empty_text(mod):
    assert mod.normalize_ellipsis("") == ""


def test_no_dots_unchanged(mod):
    assert mod.normalize_ellipsis("نص عادي") == "نص عادي"


def test_count_zero(mod):
    assert mod.ellipsis_count("لا قطع هنا") == 0


def test_count_two(mod):
    assert mod.ellipsis_count("أ… ب…") == 2


def test_count_after_normalize(mod):
    normalized = mod.normalize_ellipsis("طويل....")
    assert mod.ellipsis_count(normalized) == 1


def test_ellipsis_char_value(mod):
    assert mod.ELLIPSIS_CHAR == "…"


def test_reject_non_string_normalize(mod):
    with pytest.raises(mod.AbbrevDotsError):
        mod.normalize_ellipsis(None)


def test_reject_non_string_count(mod):
    with pytest.raises(mod.AbbrevDotsError):
        mod.ellipsis_count(7)


def test_error_is_value_error(mod):
    assert issubclass(mod.AbbrevDotsError, ValueError)
