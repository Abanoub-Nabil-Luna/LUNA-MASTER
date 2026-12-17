# -*- coding: utf-8 -*-
"""اختبارات تقليل الفراغات المزدوجة (luna_double_space_reducer) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_double_space_reducer.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_double_space_reducer", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_triple_collapses(mod):
    assert mod.reduce_double_spaces("أ   ب") == "أ ب"


def test_double_collapses(mod):
    assert mod.reduce_double_spaces("أ  ب") == "أ ب"


def test_single_unchanged(mod):
    assert mod.reduce_double_spaces("أ ب") == "أ ب"


def test_leading_run_collapses(mod):
    assert mod.reduce_double_spaces("  أ") == " أ"


def test_trailing_run_collapses(mod):
    assert mod.reduce_double_spaces("أ  ") == "أ "


def test_tabs_untouched(mod):
    assert mod.reduce_double_spaces("\t\t") == "\t\t"


def test_newlines_untouched(mod):
    assert mod.reduce_double_spaces("أ\n\nب") == "أ\n\nب"


def test_mixed_space_and_tab(mod):
    assert mod.reduce_double_spaces("أ \t ب") == "أ \t ب"


def test_multiple_runs(mod):
    assert mod.reduce_double_spaces("أ  ب   ج") == "أ ب ج"


def test_empty_text(mod):
    assert mod.reduce_double_spaces("") == ""


def test_has_double_true(mod):
    assert mod.has_double_space("أ  ب") is True


def test_has_double_false(mod):
    assert mod.has_double_space("أ ب") is False


def test_has_double_at_edges(mod):
    assert mod.has_double_space("  بداية") is True
    assert mod.has_double_space("نهاية  ") is True


def test_reject_non_string_reduce(mod):
    with pytest.raises(mod.DoubleSpaceError):
        mod.reduce_double_spaces(None)


def test_reject_non_string_has(mod):
    with pytest.raises(mod.DoubleSpaceError):
        mod.has_double_space(5)


def test_error_is_value_error(mod):
    assert issubclass(mod.DoubleSpaceError, ValueError)
