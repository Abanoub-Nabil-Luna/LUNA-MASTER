# -*- coding: utf-8 -*-
"""اختبارات محلل أسطر السجل — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "veio_log_line_parser.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_log_line_parser", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


L1 = "INFO 2026-12-17T10:00:00 بدأ التشغيل"
L2 = "ERROR 2026-12-17T10:00:05 فشل الاتصال بالخادم"
L3 = "DEBUG 2026-12-17T10:00:07 قيمة متغيرة=3"
BAD = "سطر مشوه تمامًا"


def test_parse_valid_lines(mod):
    lines = mod.parse_log_lines([L1, L2, L3])
    assert all(line.valid for line in lines)
    assert lines[0].level == "INFO" and lines[0].message == "بدأ التشغيل"
    assert lines[1].level == "ERROR"


def test_invalid_line_marked_kept(mod):
    lines = mod.parse_log_lines([L1, BAD])
    assert lines[0].valid is True
    assert lines[1].valid is False and lines[1].raw == BAD


def test_bad_timestamp_marks_invalid(mod):
    lines = mod.parse_log_lines(["INFO ليس-طابعًا رسالة"])
    assert lines[0].valid is False


def test_filter_by_level(mod):
    lines = mod.parse_log_lines([L3, L1, L2])
    kept = mod.filter_by_level(lines, "WARN")
    assert [line.level for line in kept] == ["ERROR"]
    everything = mod.filter_by_level(lines, "DEBUG")
    assert len(everything) == 3


def test_filter_rejects_unknown_level(mod):
    lines = mod.parse_log_lines([L1])
    for bad in ("VERBOSE", "", "info"):
        with pytest.raises(ValueError):
            mod.filter_by_level(lines, bad)


def test_filter_rejects_non_logline(mod):
    with pytest.raises(ValueError):
        mod.filter_by_level(["نص"], "INFO")


def test_summarize(mod):
    lines = mod.parse_log_lines([L1, L2, L3, BAD])
    stats = mod.summarize(lines)
    assert stats.total == 4 and stats.parsed == 3 and stats.invalid == 1
    assert stats.by_level == {"DEBUG": 1, "INFO": 1, "WARN": 0, "ERROR": 1}


def test_summarize_rejects_garbage_elements(mod):
    with pytest.raises(ValueError):
        mod.summarize(["ليس LogLine"])


def test_order_preserved(mod):
    lines = mod.parse_log_lines([L2, L1])
    assert lines[0].message == "فشل الاتصال بالخادم"
    assert lines[1].message == "بدأ التشغيل"


def test_logline_dict_shape(mod):
    payload = mod.parse_log_lines([L1])[0].to_dict()
    assert set(payload) == {"level", "ts", "message", "valid"}
