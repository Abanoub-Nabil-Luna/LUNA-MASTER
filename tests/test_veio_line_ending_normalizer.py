# -*- coding: utf-8 -*-
"""اختبارات توحيد نهايات الأسطر (veio_line_ending_normalizer) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_line_ending_normalizer.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_line_ending_normalizer", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_classify_crlf(mod):
    kinds = mod.classify_endings("أ\r\nب\r\n")
    assert kinds["crlf"] == 2
    assert kinds["cr"] == 0
    assert kinds["lf"] == 0


def test_classify_lone_cr(mod):
    kinds = mod.classify_endings("أ\rب")
    assert kinds["cr"] == 1
    assert kinds["crlf"] == 0


def test_classify_mixed(mod):
    kinds = mod.classify_endings("أ\r\nب\rج\n")
    assert kinds["crlf"] == 1
    assert kinds["cr"] == 1
    assert kinds["lf"] == 1


def test_normalize_crlf(mod):
    assert mod.normalize_endings("أ\r\nب") == "أ\nب"


def test_normalize_lone_cr(mod):
    assert mod.normalize_endings("أ\rب") == "أ\nب"


def test_normalize_mixed(mod):
    assert mod.normalize_endings("أ\r\nب\rج\n") == "أ\nب\nج\n"


def test_normalize_no_cr_change(mod):
    assert mod.normalize_endings("سطر\nثانٍ") == "سطر\nثانٍ"


def test_normalize_idempotent(mod):
    once = mod.normalize_endings("أ\r\nب\r")
    assert mod.normalize_endings(once) == once


def test_stats_match_classify(mod):
    stats = mod.normalize_with_stats("أ\r\nب\rج")
    assert stats["replaced_crlf"] == 1
    assert stats["replaced_cr"] == 1
    assert "\r" not in stats["text"]


def test_is_normalized_true_false(mod):
    assert mod.is_normalized("سطر\nثانٍ") is True
    assert mod.is_normalized("سطر\r\nثانٍ") is False


def test_empty_text(mod):
    assert mod.normalize_endings("") == ""
    assert mod.classify_endings("") == {"crlf": 0, "cr": 0, "lf": 0}


def test_reject_non_string(mod):
    with pytest.raises(mod.LineEndingError):
        mod.normalize_endings(b"line")
    with pytest.raises(mod.LineEndingError):
        mod.classify_endings(None)


def test_error_is_value_error(mod):
    assert issubclass(mod.LineEndingError, ValueError)

