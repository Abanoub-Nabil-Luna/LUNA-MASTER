# -*- coding: utf-8 -*-
"""اختبارات أولوية الاقتطاع (veio_clip_priority_rules) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_clip_priority_rules.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_clip_priority_rules", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_priorities_order(mod):
    assert mod.PRIORITIES == ("title", "summary", "body")


def test_empty_input(mod):
    assert mod.clip_lines([], 5) == []


def test_zero_limit_drops_all(mod):
    lines = [("body", "سطر"), ("summary", "ملخص")]
    assert mod.clip_lines(lines, 0) == []


def test_title_always_kept_beyond_limit(mod):
    lines = [("title", "عنوان"), ("body", "متن")]
    assert mod.clip_lines(lines, 0) == ["عنوان"]


def test_title_plus_body_within_limit(mod):
    lines = [("title", "عنوان"), ("body", "متن")]
    assert mod.clip_lines(lines, 2) == ["عنوان", "متن"]


def test_summary_before_body(mod):
    lines = [("body", "متن1"), ("summary", "ملخص")]
    result = mod.clip_lines(lines, 1)
    assert result == ["ملخص"]


def test_body_order_preserved(mod):
    lines = [("body", "أول"), ("body", "ثاني"), ("body", "ثالث")]
    assert mod.clip_lines(lines, 2) == ["أول", "ثاني"]


def test_unknown_class_treated_as_body(mod):
    lines = [("meta", "متن"), ("summary", "ملخص")]
    assert mod.clip_lines(lines, 1) == ["ملخص"]


def test_result_order_titles_summaries_bodies(mod):
    lines = [("body", "م"), ("summary", "ص"), ("title", "ع")]
    assert mod.clip_lines(lines, 3) == ["ع", "ص", "م"]


def test_limit_counts_titles(mod):
    lines = [("title", "عنوان"), ("summary", "ملخص"), ("body", "متن")]
    assert mod.clip_lines(lines, 2) == ["عنوان", "ملخص"]


def test_reject_non_list(mod):
    with pytest.raises(mod.ClipPriorityError):
        mod.clip_lines("نص", 3)


def test_reject_bad_pair(mod):
    with pytest.raises(mod.ClipPriorityError):
        mod.clip_lines([("body",)], 3)


def test_reject_non_string_class(mod):
    with pytest.raises(mod.ClipPriorityError):
        mod.clip_lines([(1, "نص")], 3)


def test_reject_negative_limit(mod):
    with pytest.raises(mod.ClipPriorityError):
        mod.clip_lines([("body", "نص")], -1)


def test_reject_bool_limit(mod):
    with pytest.raises(mod.ClipPriorityError):
        mod.clip_lines([("body", "نص")], True)


def test_error_is_value_error(mod):
    assert issubclass(mod.ClipPriorityError, ValueError)
