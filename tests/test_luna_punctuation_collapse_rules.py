# -*- coding: utf-8 -*-
"""اختبارات ضغط الترقيم (luna_punctuation_collapse_rules) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_punctuation_collapse_rules.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_punctuation_collapse_rules", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_ellipsis_three_dots(mod):
    assert mod.normalize_ellipsis("انتظر...") == "انتظر…"


def test_ellipsis_many_dots(mod):
    assert mod.normalize_ellipsis("انتظر.....") == "انتظر…"


def test_ellipsis_two_dots_kept(mod):
    assert mod.normalize_ellipsis("نقطتان..") == "نقطتان.."


def test_ellipsis_single_kept(mod):
    assert mod.normalize_ellipsis("نهاية.") == "نهاية."


def test_collapse_exclamations(mod):
    assert mod.collapse_marks("رائع!!!") == "رائع!"


def test_collapse_question_arabic(mod):
    assert mod.collapse_marks("ماذا؟؟؟") == "ماذا؟"


def test_collapse_mixed_marks_separately(mod):
    assert mod.collapse_marks("!!؟؟") == "!؟"


def test_collapse_custom_max_run(mod):
    assert mod.collapse_marks("!!!!", 2) == "!!"


def test_letters_never_collapsed(mod):
    assert mod.collapse_marks("اااا") == "اااا"


def test_comma_runs(mod):
    assert mod.collapse_marks("عنصر،،، عنصر") == "عنصر، عنصر"


def test_collapse_all_order(mod):
    assert mod.collapse_all("ماذا؟؟؟ ...") == "ماذا؟ …"
    assert mod.collapse_all("end...") == mod.collapse_marks(mod.normalize_ellipsis("end..."))


def test_idempotent(mod):
    once = mod.collapse_all("!!! ماذا؟؟؟ ...")
    assert mod.collapse_all(once) == once


def test_empty_text(mod):
    assert mod.collapse_all("") == ""
    assert mod.normalize_ellipsis("") == ""


def test_reject_non_string(mod):
    with pytest.raises(mod.PunctuationError):
        mod.collapse_marks(7)


def test_reject_zero_max_run(mod):
    with pytest.raises(mod.PunctuationError):
        mod.collapse_marks("نص", 0)


def test_reject_bool_max_run(mod):
    with pytest.raises(mod.PunctuationError):
        mod.collapse_marks("نص", True)


def test_error_is_value_error(mod):
    assert issubclass(mod.PunctuationError, ValueError)

