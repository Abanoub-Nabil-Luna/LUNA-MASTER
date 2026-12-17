# -*- coding: utf-8 -*-
"""اختبارات ضامّ الشرطات — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_hyphen_joiner.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_hyphen_joiner", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_spaced_hyphen_joined(mod):
    assert mod.join_hyphens("كلمة - كلمة") == "كلمة-كلمة"


def test_run_collapsed(mod):
    assert mod.join_hyphens("أ--ب") == "أ-ب"


def test_long_run_collapsed(mod):
    assert mod.join_hyphens("أ-----ب") == "أ-ب"


def test_tight_hyphen_unchanged(mod):
    assert mod.join_hyphens("كلمة-كلمة") == "كلمة-كلمة"


def test_no_hyphen_unchanged(mod):
    assert mod.join_hyphens("نص عادي") == "نص عادي"


def test_empty_unchanged(mod):
    assert mod.join_hyphens("") == ""


def test_leading_hyphen_drops_space_after(mod):
    assert mod.join_hyphens("- نص") == "-نص"


def test_trailing_hyphen_drops_space_before(mod):
    assert mod.join_hyphens("نص -") == "نص-"


def test_no_space_around_hyphen_in_result(mod):
    for src in ("أ - ب", "أ--ب", "أ - - ب", "- أ"):
        out = mod.join_hyphens(src)
        assert " -" not in out and "- " not in out


def test_multiple_pairs_all_joined(mod):
    assert mod.join_hyphens("أ - ب - ج") == "أ-ب-ج"


def test_reject_non_str(mod):
    with pytest.raises(mod.HyphenJoinError):
        mod.join_hyphens(9)


def test_reject_none(mod):
    with pytest.raises(mod.HyphenJoinError):
        mod.join_hyphens(None)


def test_reject_bool(mod):
    with pytest.raises(mod.HyphenJoinError):
        mod.join_hyphens(True)


def test_error_is_value_error(mod):
    assert issubclass(mod.HyphenJoinError, ValueError)
