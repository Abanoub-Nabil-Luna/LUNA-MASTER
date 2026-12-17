# -*- coding: utf-8 -*-
"""اختبارات تقرير مختبر الجودة — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "loky_quality_lab_report.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("loky_quality_lab_report", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def check(name, status, detail=""):
    return {"name": name, "status": status, "detail": detail}


def module(name, checks):
    return {"module": name, "checks": checks}


def test_all_pass_gives_pass(mod):
    report = mod.compile_lab_report([
        module("a", [check("x", "pass"), check("y", "pass")]),
        module("b", [check("x", "pass")]),
    ])
    assert report.verdict == "pass"
    assert report.module_count == 2 and report.check_count == 3
    assert report.to_dict()["failed"] == []


def test_any_fail_gives_fail(mod):
    report = mod.compile_lab_report([
        module("a", [check("x", "pass")]),
        module("b", [check("y", "fail", "السبب")]),
    ])
    assert report.verdict == "fail"
    assert report.failed == ("b.y",)


def test_warn_without_fail_gives_warn(mod):
    report = mod.compile_lab_report([module("a", [check("x", "warn")])])
    assert report.verdict == "warn" and report.warned == ("a.x",)


def test_conflicting_check_status_fails_the_lab(mod):
    report = mod.compile_lab_report([
        module("a", [check("schema", "pass")]),
        module("b", [check("schema", "fail")]),
    ])
    assert report.verdict == "fail"
    assert report.conflicts == ("schema: pass ثم fail",)


def test_conflict_deduplicated(mod):
    report = mod.compile_lab_report([
        module("a", [check("schema", "pass")]),
        module("b", [check("schema", "fail")]),
        module("c", [check("schema", "fail")]),
    ])
    assert report.conflicts == ("schema: pass ثم fail",)


def test_invalid_status_rejected(mod):
    with pytest.raises(mod.LabReportError):
        mod.compile_lab_report([module("a", [check("x", "maybe")])])


def test_missing_module_name_rejected(mod):
    with pytest.raises(mod.LabReportError):
        mod.compile_lab_report([module("", [check("x", "pass")])])


def test_missing_checks_rejected(mod):
    with pytest.raises(mod.LabReportError):
        mod.compile_lab_report([{"module": "a"}])


def test_non_mapping_report_rejected(mod):
    with pytest.raises(mod.LabReportError):
        mod.compile_lab_report(["تقرير"])


def test_lab_verdict_guard(mod):
    with pytest.raises(mod.LabReportError):
        mod.lab_verdict({"verdict": "pass"})
    report = mod.compile_lab_report([module("a", [check("x", "pass")])])
    assert mod.lab_verdict(report) == "pass"
