# -*- coding: utf-8 -*-
"""اختبارات نموذج فيض التبويبات (veio_tab_bar_overflow_model) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_tab_bar_overflow_model.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_tab_bar_overflow_model", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_ellipsis_char(mod):
    assert mod.ELLIPSIS == "…"


def test_counts_overflow(mod):
    titles = ["أ", "ب", "ج", "د", "هـ"]
    result = mod.visible_counts(titles, 300, 100)
    assert result == {"visible": 3, "hidden": 2, "capacity": 3}


def test_counts_no_overflow(mod):
    titles = ["أ", "ب"]
    result = mod.visible_counts(titles, 500, 100)
    assert result["visible"] == 2
    assert result["hidden"] == 0


def test_counts_capacity_zero(mod):
    result = mod.visible_counts(["أ"], 50, 100)
    assert result["visible"] == 0
    assert result["hidden"] == 1
    assert result["capacity"] == 0


def test_counts_exact_fit(mod):
    titles = ["أ", "ب", "ج"]
    result = mod.visible_counts(titles, 300, 100)
    assert result["hidden"] == 0


def test_label_overflow(mod):
    assert mod.overflow_label(["أ", "ب", "ج", "د"], 3) == ["أ", "ب", "…"]


def test_label_capacity_one(mod):
    assert mod.overflow_label(["أ", "ب"], 1) == ["…"]


def test_label_capacity_zero(mod):
    assert mod.overflow_label(["أ", "ب"], 0) == []


def test_label_no_overflow(mod):
    assert mod.overflow_label(["أ", "ب"], 5) == ["أ", "ب"]


def test_label_exact_fit(mod):
    assert mod.overflow_label(["أ", "ب"], 2) == ["أ", "ب"]


def test_label_empty_titles(mod):
    assert mod.overflow_label([], 3) == []


def test_original_not_mutated(mod):
    titles = ["أ", "ب", "ج"]
    mod.overflow_label(titles, 2)
    assert titles == ["أ", "ب", "ج"]


def test_reject_negative_width(mod):
    with pytest.raises(mod.TabOverflowError):
        mod.visible_counts(["أ"], -5, 100)


def test_reject_zero_tab_width(mod):
    with pytest.raises(mod.TabOverflowError):
        mod.visible_counts(["أ"], 300, 0)


def test_reject_non_list_titles(mod):
    with pytest.raises(mod.TabOverflowError):
        mod.visible_counts("عناوين", 300, 100)


def test_reject_non_string_title(mod):
    with pytest.raises(mod.TabOverflowError):
        mod.overflow_label(["أ", 5], 2)


def test_reject_negative_capacity(mod):
    with pytest.raises(mod.TabOverflowError):
        mod.overflow_label(["أ"], -1)


def test_error_is_value_error(mod):
    assert issubclass(mod.TabOverflowError, ValueError)
