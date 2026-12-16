# -*- coding: utf-8 -*-
"""اختبارات أداة تطبيق نتائج قبول الجهاز — offscreen بالكامل بملفات مؤقتة."""
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tools" / "apply_device_acceptance.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("apply_device_acceptance", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _audit(tmp_path: Path):
    audit = {"version": 1, "systems": [
        {"number": 12, "implementation_state": "partial", "runtime_connected": False, "verified": False},
        {"number": 13, "implementation_state": "partial", "runtime_connected": False, "verified": False},
        {"number": 60, "implementation_state": "partial", "runtime_connected": False, "verified": False},
    ]}
    path = tmp_path / "audit.json"
    path.write_text(json.dumps(audit, ensure_ascii=False), encoding="utf-8")
    return path


def _reports(tmp_path: Path):
    reports = tmp_path / "reports"
    reports.mkdir()
    # مخطط A (#404): results قائمة
    (reports / "device-acceptance-1.json").write_text(json.dumps({
        "generated_at": "2026-12-17T10:00:00",
        "results": [
            {"system": "60", "status": "passed"},
            {"system": "13", "status": "failed"},
        ],
    }, ensure_ascii=False), encoding="utf-8")
    # مخطط B (#430): systems قاموس
    (reports / "device-acceptance-12-13-27.json").write_text(json.dumps({
        "generated_at": "2026-12-17T11:00:00",
        "systems": {"12": {"status": "passed"}, "13": {"status": "skipped"}},
    }, ensure_ascii=False), encoding="utf-8")
    return reports


def test_collect_latest_mixed_schemas(mod, tmp_path):
    statuses = mod.collect_latest(_reports(tmp_path))
    assert statuses == {"60": "passed", "13": "skipped", "12": "passed"}


def test_failed_then_skipped_blocks_raise(mod, tmp_path):
    statuses = mod.collect_latest(_reports(tmp_path))
    # أحدث تقرير للنظام 13 هو skipped (11:00) — لا رفع
    assert statuses["13"] != "passed"


def test_apply_view_only_leaves_file_untouched(mod, tmp_path):
    audit_path = _audit(tmp_path)
    before = audit_path.read_text(encoding="utf-8")
    summary = mod.apply(audit_path, _reports(tmp_path))
    assert sorted(summary["raised_rc"]) == ["12", "60"]
    assert audit_path.read_text(encoding="utf-8") == before  # بلا --write: لا كتابة


def test_apply_write_raises_rc_only(mod, tmp_path):
    audit_path = _audit(tmp_path)
    mod.apply(audit_path, _reports(tmp_path), write=True)
    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    by_num = {s["number"]: s for s in audit["systems"]}
    assert by_num[12]["runtime_connected"] is True
    assert by_num[60]["runtime_connected"] is True
    assert by_num[13]["runtime_connected"] is False  # skipped لا يرفع
    assert all(s["verified"] is False for s in audit["systems"])  # بلا العلم: لا verified
    assert all(s["implementation_state"] == "partial" for s in audit["systems"])  # لا يُمس


def test_raise_verified_flag_only(mod, tmp_path):
    audit_path = _audit(tmp_path)
    mod.apply(audit_path, _reports(tmp_path), raise_verified=True, write=True)
    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    by_num = {s["number"]: s for s in audit["systems"]}
    assert by_num[12]["verified"] is True
    assert by_num[60]["verified"] is True
    assert by_num[13]["verified"] is False


def test_latest_report_wins_per_system(mod, tmp_path):
    reports = tmp_path / "reports2"
    reports.mkdir()
    (reports / "a.json").write_text(json.dumps({
        "generated_at": "2026-12-17T09:00:00",
        "systems": {"12": {"status": "failed"}},
    }), encoding="utf-8")
    (reports / "b.json").write_text(json.dumps({
        "generated_at": "2026-12-17T12:00:00",
        "systems": {"12": {"status": "passed"}},
    }), encoding="utf-8")
    statuses = mod.collect_latest(reports)
    assert statuses["12"] == "passed"  # الأحدث يفوز


def test_missing_reports_dir_is_noop(mod, tmp_path):
    audit_path = _audit(tmp_path)
    summary = mod.apply(audit_path, tmp_path / "nowhere")
    assert summary["raised_rc"] == [] and summary["not_passed"] == []
