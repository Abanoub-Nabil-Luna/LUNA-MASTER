# -*- coding: utf-8 -*-
"""لوحة الوعي الذاتي (النظام 60): ربط القدرات بالحالة الحية وآخر الأخطاء.

يثبت أن اللوحة تعرض فقط ما سُجّل صراحة: صفر أنظمة متصلة افتراضيًا،
وقت تشغيل محسوب من started_at، وآخر أخطاء من السجل الموحد المنظّف.
"""
from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
sys.path.insert(0, str(BASE / "modules"))

from lok_capabilities import CapabilityRegistry, SelfAwarenessDashboard  # noqa: E402
from loky_error_log import ErrorLog  # noqa: E402
import loky_system_registry as systems_registry  # noqa: E402


NOW = datetime(2026, 12, 15, 12, 0, 0, tzinfo=timezone.utc)


@pytest.fixture(autouse=True)
def _isolated_runtime_state():
    systems_registry.clear_runtime()
    yield
    systems_registry.clear_runtime()


@pytest.fixture
def root(tmp_path):
    """جذر مشروع مؤقت: اللوحة وسجل الأخطاء يكتبان تحته فقط."""
    return tmp_path


def _dashboard(root, **kwargs):
    return SelfAwarenessDashboard(root, system_registry=systems_registry, **kwargs)


# ---------------- الحالة الحية: صريحة فقط ----------------

def test_zero_live_systems_by_default(root):
    report = _dashboard(root).report(now=NOW)
    assert "المتصلة حيًا الآن: 0 من 60" in report


def test_registered_runtime_appears_live(root):
    systems_registry.register_runtime("files_data", connected=True, since="2026-12-15T10:00:00+02:00")
    systems_registry.register_runtime("internet_research", connected=False)
    report = _dashboard(root).report(now=NOW)
    assert "المتصلة حيًا الآن: 1 من 60" in report
    rows = {row["id"]: row for row in systems_registry.live_runtime_rows()}
    assert rows["files_data"]["live_connected"] is True
    assert rows["files_data"]["live_since"] == "2026-12-15T10:00:00+02:00"
    assert rows["internet_research"]["live_connected"] is False
    assert rows["study_center"]["live_connected"] is False  # غير مسجّل = غير متصل


def test_register_runtime_rejects_unknown_system(root):
    with pytest.raises(KeyError):
        systems_registry.register_runtime("not_a_system", connected=True)


def test_clear_runtime_for_one_or_all(root):
    systems_registry.register_runtime("files_data", connected=True)
    systems_registry.register_runtime("security_governance", connected=True)
    systems_registry.clear_runtime("files_data")
    assert systems_registry.live_runtime_count() == 1
    systems_registry.clear_runtime()
    assert systems_registry.live_runtime_count() == 0


def test_catalog_snapshot_is_not_mutated_by_runtime_registration(root):
    before = {row["id"]: row["runtime_connected"] for row in systems_registry.list_systems()}
    systems_registry.register_runtime("files_data", connected=True)
    after = {row["id"]: row["runtime_connected"] for row in systems_registry.list_systems()}
    assert before == after  # الحالة الحية لا تغير الكتالوج الثابت بالأدلة


# ---------------- وقت التشغيل ----------------

def test_uptime_hours_and_minutes(root):
    started = NOW - timedelta(minutes=90)
    assert _dashboard(root, started_at=started).uptime_text(NOW) == "وقت التشغيل: 1 ساعة و30 دقيقة."


def test_uptime_minutes_and_seconds(root):
    started = NOW - timedelta(minutes=5, seconds=40)
    assert _dashboard(root, started_at=started).uptime_text(NOW) == "وقت التشغيل: 5 دقيقة و40 ثانية."


def test_uptime_without_started_at(root):
    assert _dashboard(root).uptime_text(NOW) == "وقت التشغيل: غير مسجّل بعد."


def test_uptime_never_negative(root):
    started = NOW + timedelta(hours=2)  # ساعة جهاز متقدمة بالخطأ
    assert _dashboard(root, started_at=started).uptime_text(NOW) == "وقت التشغيل: 0 دقيقة و0 ثانية."


def test_uptime_tolerates_mixed_timezone_awareness(root):
    started = datetime(2026, 12, 15, 11, 30, 0)  # naive
    assert _dashboard(root, started_at=started).uptime_text(NOW.replace(tzinfo=None)) == "وقت التشغيل: 30 دقيقة و0 ثانية."


# ---------------- موارد الجهاز: قراءة فقط ----------------

def test_resource_text_reports_live_metrics_and_runtime_link(root):
    def provider():
        systems_registry.register_runtime(
            "observability", connected=True, since=NOW.isoformat()
        )
        return {
            "cpu_percent": 27.5,
            "memory_percent": 63.2,
            "process_rss_bytes": 5 * 1024 * 1024,
        }

    dashboard = _dashboard(root, resource_provider=provider)
    report = dashboard.report(now=NOW)
    assert "المعالج 27.5%" in report
    assert "الذاكرة 63.2%" in report
    assert "استهلاك VEIO 5.0 MiB" in report
    assert "المتصلة حيًا الآن: 1 من 60" in report


def test_resource_text_without_provider_is_explicit(root):
    assert _dashboard(root).resource_text() == "قياس موارد الجهاز: غير موصول."


def test_resource_text_handles_unavailable_or_invalid_metrics(root):
    def unavailable_provider():
        raise OSError("device unavailable")

    unavailable = _dashboard(root, resource_provider=unavailable_provider)
    assert "تعذر قياس موارد الجهاز: OSError" == unavailable.resource_text()

    invalid = _dashboard(
        root,
        resource_provider=lambda: {
            "cpu_percent": float("nan"),
            "memory_percent": 10.0,
            "process_rss_bytes": 1,
        },
    )
    assert "تعذر قياس موارد الجهاز: ValueError" == invalid.resource_text()


# ---------------- آخر الأخطاء ----------------

def test_report_without_error_log_binding(root):
    report = _dashboard(root).report(now=NOW)
    assert "لم يُوصل سجل الأخطاء بعد" in report


def test_report_shows_scrubbed_errors_tail(root):
    log = ErrorLog(root)
    log.record("vision_test", ValueError("فشل تحليل الصورة secret=abc123"))
    report = _dashboard(root, error_log=log).report(now=NOW)
    assert "فشل تحليل الصورة" in report
    assert "abc123" not in report  # السجل ينظف الأسرار قبل عرضها
    assert "آخر الأخطاء:" in report


def test_report_empty_error_log(root):
    report = _dashboard(root, error_log=ErrorLog(root)).report(now=NOW)
    assert "سجل الأخطاء فارغ" in report


# ---------------- التكامل مع سجل القدرات ----------------

def test_report_includes_capability_summary(root):
    report = _dashboard(root).report(now=NOW)
    assert "إجمالي المهارات:" in report
    assert "كتالوج الأنظمة: 60 نظامًا" in report


def test_dashboard_reuses_application_capability_registry(root):
    registry = CapabilityRegistry(root)
    dashboard = SelfAwarenessDashboard(
        root,
        capability_registry=registry,
        system_registry=systems_registry,
    )
    assert dashboard.capabilities is registry


def test_dashboard_capability_switches_still_persist(root):
    dashboard = _dashboard(root)
    dashboard.capabilities.set_enabled("ocr", True)
    assert CapabilityRegistry(root).enabled("ocr")


def test_dashboard_lazy_registry_import(root):
    # بلا تمرير system_registry صراحة: يستورد loky_system_registry بنفسه.
    dashboard = SelfAwarenessDashboard(root)
    assert dashboard.systems.summary()["total"] == 60
