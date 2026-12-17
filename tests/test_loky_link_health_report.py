# -*- coding: utf-8 -*-
"""اختبارات تقرير الصحة — pytest محلي خالص."""

import pytest

from modules.core.loky_link_health_report import (
    HealthReportError,
    build_health_report,
    should_show_banner,
)

NOW = 1_000_000


def _healthy():
    return {"last_ok_ts": NOW, "disk_free_pct": 50, "quota_used_pct": 20,
            "recent_errors": 0}


def test_healthy_report():
    r = build_health_report(_healthy(), NOW)
    assert r["score"] == 8 and r["status"] == "سليم"
    assert r["notes"] == ["لا ملاحظات"]
    assert should_show_banner(r) is False


def test_degraded_report():
    checks = _healthy()
    checks["disk_free_pct"] = 10
    checks["quota_used_pct"] = 90
    r = build_health_report(checks, NOW)
    assert r["score"] == 6
    assert r["status"] == "يحتاج انتباه"
    assert "المساحة منخفضة" in r["notes"]
    assert "الحصة شبه مستنفدة" in r["notes"]
    assert should_show_banner(r) is True


def test_critical_report():
    checks = {"last_ok_ts": 0, "disk_free_pct": 1, "quota_used_pct": 99,
              "recent_errors": 50}
    r = build_health_report(checks, NOW)
    assert r["score"] == 0
    assert r["status"] == "حرج"


def test_connectivity_aging():
    assert build_health_report({"last_ok_ts": NOW - 30_000, "disk_free_pct": 50,
                                "quota_used_pct": 0, "recent_errors": 0}, NOW)["score"] == 8
    r2 = build_health_report({"last_ok_ts": NOW - 300_000, "disk_free_pct": 50,
                              "quota_used_pct": 0, "recent_errors": 0}, NOW)
    assert r2["score"] == 7  # اتصال 1 بدل 2


def test_validation():
    with pytest.raises(HealthReportError):
        build_health_report({"disk_free_pct": 150}, NOW)
    with pytest.raises(HealthReportError):
        build_health_report({"quota_used_pct": -1}, NOW)
    with pytest.raises(HealthReportError):
        build_health_report({"recent_errors": -2}, NOW)
    with pytest.raises(HealthReportError):
        build_health_report("ليست فحوصات", NOW)
