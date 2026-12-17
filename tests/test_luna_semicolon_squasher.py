# -*- coding: utf-8 -*-
"""اختبارات ضاغط الفواصل المنقوطة — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_semicolon_squasher.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_semicolon_squasher", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_space_before_removed(mod):
    assert mod.squash_semicolons("أ ؛ ب") == "أ؛ ب"


def test_run_collapsed(mod):
    assert mod.squash_semicolons("أ؛؛؛ب") == "أ؛ب"


def test_latin_replaced(mod):
    assert mod.squash_semicolons("أ; ب") == "أ؛ ب"


def test_mixed_run_collapsed(mod):
    assert mod.squash_semicolons("أ ؛؛; ب") == "أ؛ ب"


def test_no_semicolon_unchanged(mod):
    assert mod.squash_semicolons("نص عادي") == "نص عادي"


def test_empty_unchanged(mod):
    assert mod.squash_semicolons("") == ""


def test_no_latin_in_result(mod):
    for src in ("أ ؛ ب", "أ؛؛؛ب", "أ; ب", "x;;;y"):
        assert ";" not in mod.squash_semicolons(src)


def test_trailing_run_kept(mod):
    assert mod.squash_semicolons("نهاية؛؛") == "نهاية؛"


def test_leading_run_kept(mod):
    assert mod.squash_semicolons("؛بداية") == "؛بداية"


def test_length_never_grows_past_needed(mod):
    src = "أ ؛؛؛؛ ب"
    assert len(mod.squash_semicolons(src)) < len(src)


def test_reject_non_str(mod):
    with pytest.raises(mod.SemicolonSquashError):
        mod.squash_semicolons(42)


def test_reject_none(mod):
    with pytest.raises(mod.SemicolonSquashError):
        mod.squash_semicolons(None)


def test_reject_bool(mod):
    with pytest.raises(mod.SemicolonSquashError):
        mod.squash_semicolons(True)


def test_error_is_value_error(mod):
    assert issubclass(mod.SemicolonSquashError, ValueError)
