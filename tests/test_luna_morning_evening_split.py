# -*- coding: utf-8 -*-
"""اختبارات قسمة الإدخالات (luna_morning_evening_split) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_morning_evening_split.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_morning_evening_split", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_bounds(mod):
    assert mod.MORNING_START == 5
    assert mod.MORNING_END == 16


def test_basic_split(mod):
    result = mod.split_morning_evening([(8, "درس"), (20, "مراجعة")])
    assert result == {"صباح": ["درس"], "مساء": ["مراجعة"]}


def test_morning_range(mod):
    result = mod.split_morning_evening([(5, "أ"), (16, "ب"), (17, "ج"), (4, "د")])
    assert result["صباح"] == ["أ", "ب"]
    assert result["مساء"] == ["ج", "د"]


def test_midnight_evening(mod):
    result = mod.split_morning_evening([(0, "ليل")])
    assert result["مساء"] == ["ليل"]


def test_noon_morning(mod):
    result = mod.split_morning_evening([(12, "ظهر")])
    assert result["صباح"] == ["ظهر"]


def test_empty_list(mod):
    result = mod.split_morning_evening([])
    assert result == {"صباح": [], "مساء": []}


def test_all_morning(mod):
    result = mod.split_morning_evening([(6, "أ"), (7, "ب")])
    assert result["مساء"] == []


def test_order_preserved(mod):
    result = mod.split_morning_evening([(9, "ثانٍ"), (10, "أول")])
    assert result["صباح"] == ["ثانٍ", "أول"]


def test_result_keys(mod):
    result = mod.split_morning_evening([(8, "نص")])
    assert set(result.keys()) == {"صباح", "مساء"}


def test_reject_hour_24(mod):
    with pytest.raises(mod.SplitEntriesError):
        mod.split_morning_evening([(24, "نص")])


def test_reject_negative_hour(mod):
    with pytest.raises(mod.SplitEntriesError):
        mod.split_morning_evening([(-1, "نص")])


def test_reject_empty_text(mod):
    with pytest.raises(mod.SplitEntriesError):
        mod.split_morning_evening([(8, "")])


def test_reject_non_string_text(mod):
    with pytest.raises(mod.SplitEntriesError):
        mod.split_morning_evening([(8, 5)])


def test_reject_bad_pair(mod):
    with pytest.raises(mod.SplitEntriesError):
        mod.split_morning_evening([(8,)])


def test_reject_non_list(mod):
    with pytest.raises(mod.SplitEntriesError):
        mod.split_morning_evening("إدخالات")


def test_error_is_value_error(mod):
    assert issubclass(mod.SplitEntriesError, ValueError)
