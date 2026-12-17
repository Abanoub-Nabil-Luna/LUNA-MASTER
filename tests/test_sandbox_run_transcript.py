# -*- coding: utf-8 -*-
"""اختبارات محلّل سجلات تشغيل الصندوق — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "features" / "sandbox_run_transcript.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("sandbox_run_transcript", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_timeout_is_explicit_verdict(mod):
    verdict = mod.parse_transcript("anything", timed_out=True)
    assert verdict.status == "timeout" and verdict.line_count == 0
    assert not verdict.ok


def test_empty_transcript_is_distinct(mod):
    verdict = mod.parse_transcript("")
    assert verdict.status == "empty"
    assert mod.parse_transcript(None).status == "empty"


def test_error_lines_detected_case_insensitive(mod):
    text = "Step 1 ok\nERROR: access is denied\nfailed to copy"
    verdict = mod.parse_transcript(text)
    assert verdict.status == "failed"
    assert len(verdict.errors) == 2
    assert "access is denied" in verdict.errors[0].lower()


def test_success_without_markers_counts_completed(mod):
    verdict = mod.parse_transcript("cmd /c ver\nMicrosoft Windows [Version 10.0]")
    assert verdict.status == "completed" and verdict.ok
    assert verdict.errors == ()


def test_warning_lines_captured_separately(mod):
    text = "warning: old syntax\nall done"
    verdict = mod.parse_transcript(text)
    assert verdict.status == "completed"
    assert len(verdict.warnings) == 1
    assert verdict.errors == ()


def test_error_takes_priority_over_success_markers(mod):
    text = "completed successfully\nERROR: disk full"
    verdict = mod.parse_transcript(text)
    assert verdict.status == "failed"


def test_line_count_counts_non_empty_only(mod):
    verdict = mod.parse_transcript("\n\nline1\n\nline2\n")
    assert verdict.line_count == 2


def test_extract_key_lines_general(mod):
    text = "alpha beta\ngamma delta\nalpha again"
    assert mod.extract_key_lines(text, ["alpha"]) == ["alpha beta", "alpha again"]
    assert mod.extract_key_lines(text, []) == []
    assert mod.extract_key_lines("", ["x"]) == []


def test_key_lines_case_insensitive(mod):
    text = "SYSTEMINFO done"
    assert mod.extract_key_lines(text, ["systeminfo"]) == ["SYSTEMINFO done"]
