# -*- coding: utf-8 -*-
"""اختبارات كاشف علامات الدمج (luna_merge_marker_scanner) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_merge_marker_scanner.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_merge_marker_scanner", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_clean_text_has_no_markers(mod):
    result = mod.scan_markers("سطر أول\nسطر ثانٍ")
    assert result == {"starts": [], "seps": [], "ends": []}
    assert mod.has_conflicts("نص نظيف") is False


def test_single_block_positions(mod):
    text = "قبل\n<<<<<<< رأس\nجانبنا\n=======\nجانبهم\n>>>>>>> فرع\nبعد"
    result = mod.scan_markers(text)
    assert result["starts"] == [2]
    assert result["seps"] == [4]
    assert result["ends"] == [6]
    assert mod.has_conflicts(text) is True


def test_two_blocks_positions(mod):
    text = "<<<<<<<\n=======\n>>>>>>>\nنص\n<<<<<<<\n=======\n>>>>>>>"
    result = mod.scan_markers(text)
    assert result["starts"] == [1, 5]
    assert result["seps"] == [2, 6]
    assert result["ends"] == [3, 7]


def test_seven_equals_minimum(mod):
    result = mod.scan_markers("=======")
    assert result["seps"] == [1]
    assert mod.scan_markers("====")["seps"] == []


def test_balanced_single_block(mod):
    text = "<<<<<<< أ\nم\n=======\nن\n>>>>>>> ب"
    assert mod.validate_blocks(text)["balanced"] is True


def test_unbalanced_start_without_end(mod):
    text = "سليم\n<<<<<<< أ\nم\nتكملة"
    verdict = mod.validate_blocks(text)
    assert verdict["balanced"] is False
    assert verdict["problem"] == "بداية أو فاصل بلا نهاية"


def test_unbalanced_sep_without_start(mod):
    verdict = mod.validate_blocks("سطر\n=======\nسطر")
    assert verdict["balanced"] is False
    assert verdict["problem"] == "فاصل بلا بداية"


def test_unbalanced_end_without_start(mod):
    verdict = mod.validate_blocks(">>>>>>> فرع")
    assert verdict["balanced"] is False
    assert verdict["problem"] == "نهاية بلا فاصل أو بداية"


def test_unbalanced_double_start(mod):
    text = "<<<<<<< أ\n<<<<<<< ب"
    verdict = mod.validate_blocks(text)
    assert verdict["balanced"] is False
    assert verdict["problem"] == "بداية داخل كتلة قائمة"
    assert verdict["problem_line"] == 2


def test_problem_line_reported(mod):
    verdict = mod.validate_blocks("=======\nبعدها")
    assert verdict["problem_line"] == 1


def test_empty_text_balanced(mod):
    verdict = mod.validate_blocks("")
    assert verdict["balanced"] is True
    assert verdict["problem"] is None


def test_marker_with_indentation(mod):
    text = "    <<<<<<< رأس"
    assert mod.scan_markers(text)["starts"] == [1]


def test_reject_non_string(mod):
    with pytest.raises(mod.MergeMarkerError):
        mod.scan_markers(12)
    with pytest.raises(mod.MergeMarkerError):
        mod.validate_blocks(None)


def test_error_is_value_error(mod):
    assert issubclass(mod.MergeMarkerError, ValueError)
