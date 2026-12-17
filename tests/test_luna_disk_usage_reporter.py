# -*- coding: utf-8 -*-
"""اختبارات مراسل استخدام القرص — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "luna_disk_usage_reporter.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_disk_usage_reporter", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _fill(mod):
    reporter = mod.DiskUsageReporter()
    reporter.add_entry("usr/local/lib", 500, 40)
    reporter.add_entry("usr/share/doc", 100, 10)
    reporter.add_entry("var/log/app", 300, 25)
    reporter.add_entry("home/user", 700, 90)
    return reporter


def test_totals(mod):
    report = _fill(mod).report()
    assert report["total_size"] == 1600
    assert report["total_files"] == 165
    assert report["entries"] == 4
    assert report["skipped"] == 0


def test_branch_aggregation(mod):
    report = _fill(mod).report()
    branches = {item["branch"]: item for item in report["branches"]}
    assert branches["usr"]["size"] == 600
    assert branches["usr"]["count"] == 2
    assert branches["var"]["size"] == 300
    assert branches["home"]["pct"] == 43.75


def test_branch_ordering_by_size_desc(mod):
    report = _fill(mod).report()
    order = [item["branch"] for item in report["branches"]]
    assert order == ["home", "usr", "var"]


def test_largest_top_n(mod):
    report = _fill(mod).report(top=2)
    assert [entry["path"] for entry in report["largest"]] == ["home/user", "usr/local/lib"]
    full = _fill(mod).report()
    assert len(full["largest"]) == 4


def test_windows_and_posix_paths(mod):
    reporter = mod.DiskUsageReporter()
    reporter.add_entry("C:\\Users\\data", 50, 5)
    reporter.add_entry("C:/Users/cache", 60, 6)
    report = reporter.report()
    branches = {item["branch"]: item["size"] for item in report["branches"]}
    assert branches["C:"] == 110


def test_skipped_malformed(mod):
    reporter = mod.DiskUsageReporter()
    reporter.add_entry("", 10, 1)
    reporter.add_entry("   ", 10, 1)
    reporter.add_entry("ok", -1, 1)
    reporter.add_entry("ok", 1, -1)
    reporter.add_entry("ok", 1.5, 1)
    reporter.add_entry("///", 10, 1)      # مسار بلا فرع
    reporter.add_entry(42, 10, 1)
    reporter.add_entry("valid", 10, 1)
    assert reporter.count() == 1
    assert reporter.report()["skipped"] == 7


def test_zero_totals_safe_pct(mod):
    reporter = mod.DiskUsageReporter()
    reporter.add_entry("empty/branch", 0, 0)
    report = reporter.report()
    assert report["branches"][0]["pct"] == 0.0


def test_report_top_validation(mod):
    reporter = _fill(mod)
    for bad in (0, -1, True, "عشرة"):
        with pytest.raises(mod.UsageError):
            reporter.report(top=bad)


def test_empty_reporter(mod):
    report = mod.DiskUsageReporter().report()
    assert report["total_size"] == 0
    assert report["branches"] == []
    assert report["largest"] == []
