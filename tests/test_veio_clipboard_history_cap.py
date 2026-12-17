# -*- coding: utf-8 -*-
"""اختبارات سقف الحافظة (veio_clipboard_history_cap) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_clipboard_history_cap.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_clipboard_history_cap", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_cap_two_of_four(mod):
    assert mod.cap_history(["أ", "ب", "ج", "د"], 2) == ["د", "ج"]


def test_cap_three_of_five(mod):
    assert mod.cap_history(["1", "2", "3", "4", "5"], 3) == ["5", "4", "3"]


def test_cap_zero(mod):
    assert mod.cap_history(["أ", "ب"], 0) == []


def test_cap_larger_than_length(mod):
    assert mod.cap_history(["أ", "ب"], 10) == ["ب", "أ"]


def test_cap_equals_length(mod):
    assert mod.cap_history(["أ", "ب"], 2) == ["ب", "أ"]


def test_empty_input(mod):
    assert mod.cap_history([], 3) == []


def test_original_not_mutated(mod):
    items = ["أ", "ب", "ج"]
    mod.cap_history(items, 2)
    assert items == ["أ", "ب", "ج"]


def test_peek_latest(mod):
    assert mod.peek_latest(["أ", "ب"]) == "ب"


def test_peek_empty_default(mod):
    assert mod.peek_latest([]) == ""
    assert mod.peek_latest([], "لا شيء") == "لا شيء"


def test_reject_non_list(mod):
    with pytest.raises(mod.ClipboardCapError):
        mod.cap_history("نص", 2)


def test_reject_non_string_item(mod):
    with pytest.raises(mod.ClipboardCapError):
        mod.cap_history(["أ", 5], 2)


def test_reject_negative_cap(mod):
    with pytest.raises(mod.ClipboardCapError):
        mod.cap_history(["أ"], -1)


def test_reject_bool_cap(mod):
    with pytest.raises(mod.ClipboardCapError):
        mod.cap_history(["أ"], True)


def test_reject_non_string_default(mod):
    with pytest.raises(mod.ClipboardCapError):
        mod.peek_latest([], 3)


def test_error_is_value_error(mod):
    assert issubclass(mod.ClipboardCapError, ValueError)
