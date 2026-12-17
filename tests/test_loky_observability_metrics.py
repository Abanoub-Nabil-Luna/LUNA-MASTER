# -*- coding: utf-8 -*-
"""اختبارات سجل المقاييس الموحد للمراقبة (النظام 24 — الجمع لا العرض).

تتحقق من: دورة حياة الإقلاع (صريح وتقديري مرة واحدة)، تنقية الصفحات وحدودها،
خنق عينات الموارد 5 ثوان والقارئ الفاشل والقارئ الافتراضي بلا psutil،
الاستعادة من ملف JSONL على مجلد مؤقت والتدوير عند 512 ك.ب، صدق فشل الحفظ،
عدم تسرب أي بيانات محادثة (قوائم مفاتيح بيضاء)، الخيط الخلفي الصريح،
ودمج LunaSystemDiagnostics (المخزن التلقائي، تعطيل بالبيئة، تقدير الإقلاع
على أول لقطة دون المساس بالسلوك القائم)، وعرض حالة الجمع في البطاقة.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "modules" / "core"))

from core_foundation.loky_observability_metrics import (
    ObservabilityMetricsStore,
    default_resource_reader,
)
from core_foundation.luna_system_diagnostics import LunaSystemDiagnostics


# ------------------------------------------------------- المخزن نفسه ------
def test_boot_lifecycle_records_started_and_completed(tmp_path):
    store = ObservabilityMetricsStore(tmp_path, file_name=tmp_path / "m.jsonl")
    store.record_boot_started()
    store.record_boot_completed(12.5)
    boot = store.collection_summary()["boot"]
    assert boot["completed_count"] == 1
    assert boot["last_completed_seconds"] == 12.5
    assert boot["estimated_count"] == 0


def test_estimated_boot_is_recorded_exactly_once(tmp_path):
    store = ObservabilityMetricsStore(tmp_path, file_name=tmp_path / "m.jsonl")
    for _ in range(3):
        store.record_boot_completed(3.2, estimated=True)
    boot = store.collection_summary()["boot"]
    assert boot["estimated_count"] == 1
    assert boot["last_estimated_seconds"] == 3.2
    # الإقلاع الحقيقي لا يتأثر بقاعدة «مرة واحدة» الخاصة بالتقديري.
    store.record_boot_completed(9.0)
    assert store.collection_summary()["boot"]["completed_count"] == 1


def test_bad_boot_values_are_ignored_honestly(tmp_path):
    store = ObservabilityMetricsStore(tmp_path, file_name=tmp_path / "m.jsonl")
    store.record_boot_completed(-1.0)
    store.record_boot_completed("not-a-number")
    store.record_boot_completed(None)
    assert store.collection_summary()["boot"]["records"] == 0


def test_pages_are_sanitized_bounded_and_summarized(tmp_path):
    store = ObservabilityMetricsStore(tmp_path, file_name=tmp_path / "m.jsonl")
    store.record_page_loaded("", 1.0)          # اسم فارغ => تجاهل
    store.record_page_loaded(None, 1.0)        # اسم غير نصي => تجاهل
    store.record_page_loaded("chat", "باطل")   # زمن غير رقمي => تجاهل
    store.record_page_loaded("x" * 100, 0.5)   # اسم طويل => يُقص إلى 40
    for i in range(60):
        store.record_page_loaded(f"p{i}", 0.1 + (i % 7) * 0.2)
    summary = store.summary()
    assert summary["pages"]["count"] == 61
    long_pages = [p for p in store._pages if p.get("page", "").startswith("xxx")]
    assert long_pages and len(long_pages[0]["page"]) == 40
    stats = summary["pages"]
    assert stats["max_seconds"] >= stats["p95_seconds"] >= stats["avg_seconds"]


def test_resource_sampling_is_throttled_to_five_seconds(tmp_path):
    calls = {"n": 0}

    def reader():
        calls["n"] += 1
        return {"available": True, "cpu_percent": 11.0, "memory_percent": 22.0}

    ticks = {"t": 0.0}
    store = ObservabilityMetricsStore(
        tmp_path, resource_reader=reader, file_name=tmp_path / "m.jsonl",
        clock=lambda: ticks["t"])
    first = store.record_resource_sample()
    second = store.record_resource_sample()          # خلال 5 ثوان => خنق
    ticks["t"] = 6.0
    third = store.record_resource_sample()
    assert first is not None and second is None and third is not None
    assert calls["n"] == 2
    forced = store.record_resource_sample(force=True)  # force يتجاوز الخنق
    assert forced is not None
    assert calls["n"] == 3


def test_resource_sample_whitelist_drops_anything_else(tmp_path):
    def reader():
        return {
            "available": True, "cpu_percent": 5.0,
            "message": "نص محادثة سرية يجب ألا يُخزَّن",
            "api_key": "sk-something",
            "password": "secret",
        }

    store = ObservabilityMetricsStore(
        tmp_path, resource_reader=reader, file_name=tmp_path / "m.jsonl")
    sample = store.record_resource_sample(force=True)
    assert sample["available"] is True and sample["cpu_percent"] == 5.0
    assert "message" not in sample and "api_key" not in sample and "password" not in sample
    dumped = json.dumps(store.summary(), ensure_ascii=False)
    assert "نص محادثة سرية" not in dumped and "sk-something" not in dumped


def test_failing_reader_yields_honest_unavailable_sample(tmp_path):
    def broken_reader():
        raise ZeroDivisionError("boom")

    store = ObservabilityMetricsStore(
        tmp_path, resource_reader=broken_reader, file_name=tmp_path / "m.jsonl")
    sample = store.record_resource_sample(force=True)
    assert sample == {"available": False, "reason": "ZeroDivisionError"}


def test_default_reader_is_honest_without_psutil(monkeypatch, tmp_path):
    monkeypatch.setitem(sys.modules, "psutil", None)  # محاكاة غياب psutil تمامًا
    sample = default_resource_reader()
    assert sample == {"available": False, "reason": "psutil_not_installed"}


def test_jsonl_roundtrip_restores_tail_and_counters(tmp_path):
    path = tmp_path / "m.jsonl"
    first = ObservabilityMetricsStore(tmp_path, file_name=path)
    first.record_boot_completed(8.0)
    first.record_page_loaded("chat", 0.4)
    first.record_page_loaded("settings", 0.2)
    first.record_resource_sample(
        snapshot={"available": True, "cpu_percent": 3.0}, force=True)
    assert first.persist_state["ok"] is True

    second = ObservabilityMetricsStore(tmp_path, file_name=path)
    assert second.persist_state["restored"] == 4
    assert second.collection_summary()["boot"]["last_completed_seconds"] == 8.0
    assert second.collection_summary()["pages"]["count"] == 2
    assert second.summary()["resource_samples_kept"] == 1


def test_file_rotation_keeps_one_backup_under_limit(tmp_path):
    path = tmp_path / "m.jsonl"
    store = ObservabilityMetricsStore(tmp_path, file_name=path)
    filler = "y" * 4000
    for _ in range(140):  # نحو 560 ك.ب إجمالًا => تدوير مضمون
        store.record_event("filler", filler)
    rotated = path.with_name(path.name + ".1")
    assert rotated.exists()
    assert path.stat().st_size <= 512 * 1024
    assert store.persist_state["ok"] is True


def test_write_failure_is_reported_honestly_without_exception(tmp_path):
    blocked = tmp_path / "blocked"
    blocked.write_text("أنا ملف لا مجلد", encoding="utf-8")
    # المسار المطلوب يقع «تحت» ملف قائم => فشل إنشاء مجلد مضمون.
    store = ObservabilityMetricsStore(
        tmp_path, file_name=blocked / "inner" / "m.jsonl")
    store.record_page_loaded("chat", 0.1)
    assert store.persist_state["ok"] is False
    assert store.persist_state["last_error"]
    assert store.summary()["counters"]["write_failures"] >= 1


def test_sampler_runs_explicitly_and_stops_cleanly(tmp_path):
    calls = {"n": 0}

    def reader():
        calls["n"] += 1
        return {"available": True, "cpu_percent": 1.0}

    store = ObservabilityMetricsStore(
        tmp_path, resource_reader=reader, file_name=tmp_path / "m.jsonl")
    assert store.start_sampler(interval=0.05) is True
    time.sleep(0.4)
    store.stop_sampler()
    stopped_calls = calls["n"]
    assert stopped_calls >= 2
    time.sleep(0.2)
    assert calls["n"] == stopped_calls            # توقف فعليًا بلا عينات جديدة
    assert store.start_sampler() is True          # ويمكن إعادة تشغيله
    store.stop_sampler()


def test_close_stops_collection_and_marks_session_end(tmp_path):
    store = ObservabilityMetricsStore(tmp_path, file_name=tmp_path / "m.jsonl")
    store.record_page_loaded("chat", 0.1)
    store.close()
    store.record_page_loaded("late", 0.1)         # بعد الإغلاق => تجاهل صامت
    summary = store.summary()
    assert summary["pages"]["count"] == 1
    assert summary["counters"]["page_records"] == 1
    assert any(e.get("page") == "session_end" for e in store.collection_summary()["recent_events"])


def test_describe_is_arabic_and_reflects_state(tmp_path):
    store = ObservabilityMetricsStore(tmp_path, file_name=tmp_path / "m.jsonl")
    store.record_page_loaded("chat", 0.2)
    text = store.describe()
    assert "سجل المقاييس الموحد" in text
    assert "1 تحميل صفحة" in text
    assert "loky_metrics.jsonl" in text


# ------------------------------------- دمج LunaSystemDiagnostics ----------
def test_diagnostics_auto_creates_store_and_writes_boot_start(tmp_path):
    diag = LunaSystemDiagnostics(tmp_path)
    assert diag.metrics_store is not None
    assert (tmp_path / "logs" / "loky_metrics.jsonl").exists()
    collection = diag.metrics_store.collection_summary()
    assert collection["available"] is True
    assert collection["boot"]["records"] >= 1


def test_diagnostics_respects_loky_metrics_disabled(monkeypatch, tmp_path):
    monkeypatch.setenv("LOKY_METRICS_DISABLED", "1")
    diag = LunaSystemDiagnostics(tmp_path)
    assert diag.metrics_store is None
    snap = diag.observability_snapshot()
    assert snap["collection"] == {"available": False, "reason": "metrics_store_unavailable"}


def test_diagnostics_accepts_explicit_store_and_feeds_pages(tmp_path):
    store = ObservabilityMetricsStore(tmp_path, file_name=tmp_path / "m.jsonl")
    diag = LunaSystemDiagnostics(tmp_path, metrics_store=store)
    diag.record_page_loaded("chat", 0.5)
    diag.record_boot_started()
    boot = diag.record_boot_completed()
    assert boot >= 0.0
    collection = store.collection_summary()
    assert collection["pages"]["count"] == 1
    assert collection["boot"]["completed_count"] == 1
    assert collection["stats"]["page_records"] == 1


def test_diagnostics_boot_without_start_still_returns_negative(tmp_path):
    """حارس انحدار: السلوك القائم (-1.0 بلا record_boot_started) يبقى كما هو."""
    diag = LunaSystemDiagnostics(tmp_path)
    assert diag.record_boot_completed() == -1.0


def test_first_snapshot_records_one_estimated_boot_without_touching_boot_seconds(tmp_path):
    diag = LunaSystemDiagnostics(tmp_path)
    assert diag.observability_snapshot()["boot_seconds"] is None  # السلوك القائم
    boot = diag.metrics_store.collection_summary()["boot"]
    assert boot["estimated_count"] == 1
    assert boot["last_estimated_seconds"] >= 0.0
    diag.observability_snapshot()  # لقطة ثانية => لا تقدير جديد
    assert diag.metrics_store.collection_summary()["boot"]["estimated_count"] == 1


def test_snapshot_collection_key_adds_without_changing_old_keys(tmp_path):
    diag = LunaSystemDiagnostics(tmp_path)
    snap = diag.observability_snapshot()
    for key in ("boot_seconds", "page_events", "page_events_total",
                "slowest_page", "resources", "anomalies"):
        assert key in snap
    assert snap["collection"]["available"] is True
    assert "session_id" in snap["collection"]
    assert snap["collection"]["persist"]["file"] == "loky_metrics.jsonl"


class _FakePsutil:
    def cpu_percent(self, interval=0):
        assert interval >= 0
        return 37.5

    def virtual_memory(self):
        return SimpleNamespace(total=16_000, available=8_000, used=8_000, percent=50.0)

    def swap_memory(self):
        return SimpleNamespace(total=4_000, used=500, percent=12.5)

    def disk_usage(self, path):
        return SimpleNamespace(total=100_000, free=25_000, used=75_000, percent=75.0)

    def cpu_count(self, logical=True):
        return 8

    def boot_time(self):
        return 1_700_000_000

    def pids(self):
        return list(range(12))


def test_snapshot_feeds_resource_sample_from_existing_health_reader(tmp_path):
    """نفس قارئ الصحة الموجود يغذي السجل — بلا قارئ جديد ولا حزم خارجية."""
    diag = LunaSystemDiagnostics(tmp_path, psutil_module=_FakePsutil())
    snap = diag.observability_snapshot()
    assert snap["resources"]["available"] is True
    collection = diag.metrics_store.collection_summary()
    assert collection["resource_samples"] >= 1
    assert collection["stats"]["resource_samples"] >= 1


def test_store_never_persists_conversation_text(tmp_path):
    store = ObservabilityMetricsStore(tmp_path, file_name=tmp_path / "m.jsonl")
    store.record_event("page", "نص محادثة سرية " * 30)   # يُقص إلى 120 حرفًا
    dumped = (tmp_path / "m.jsonl").read_text(encoding="utf-8")
    entry = json.loads(dumped.strip().splitlines()[-1])
    assert set(entry) <= {"kind", "page", "seconds", "estimated",
                          "note", "at", "session_id"}
    assert len(entry["note"]) <= 120


# ------------------------------------------------- البطاقة (Qt offscreen) --
def test_panel_shows_and_hides_collection_state(monkeypatch):
    PySide6 = pytest.importorskip("PySide6")
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication
    from modules.ui.observability_panel import ObservabilityCard

    _ = PySide6  # للاستيراد الصريح فقط
    app = QApplication.instance() or QApplication([])
    assert app is not None
    base = {
        "boot_seconds": 4.2, "page_events": [], "page_events_total": 0,
        "slowest_page": None,
        "resources": {"available": True, "health": {"cpu_percent": 9.0}},
        "anomalies": [],
    }
    card = ObservabilityCard()

    card.set_snapshot(dict(base, collection={
        "available": True, "stats": {"events": 7, "resource_samples": 3},
        "persist": {"ok": True, "file": "loky_metrics.jsonl"},
    }))
    assert card.collection_label.text()
    assert "7" in card.collection_label.text() and "3" in card.collection_label.text()
    assert "يعمل" in card.collection_label.text()

    card.set_snapshot(dict(base))  # لقطة قديمة بلا collection => يختفي (توافق خلفي)
    assert card.collection_label.text() == "" or not card.collection_label.isVisibleTo(card)

    card.set_unavailable()
    assert not card.collection_label.isVisibleTo(card)
