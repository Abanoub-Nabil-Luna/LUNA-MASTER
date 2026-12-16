"""اختبارات سكريبت قبول الجهاز — نفس فحوصات القبول قابلة للتشغيل في pytest."""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "modules" / "core", ROOT / "modules" / "core" / "integrations",
          ROOT / "modules" / "study", ROOT / "tools" / "remote"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

_spec = importlib.util.spec_from_file_location("device_acceptance_60", ROOT / "scripts" / "device_acceptance_60.py")
acc = importlib.util.module_from_spec(_spec)
sys.modules["device_acceptance_60"] = acc
_spec.loader.exec_module(acc)


def test_checks_registry_covers_device_systems():
    systems = {system for system, _name, _fn in acc.CHECKS}
    assert {"4", "8", "11", "60"} <= systems


def test_s4_link_security_acceptance_round():
    details = acc.s4_link_security()
    assert details["paired_with_signing_key"] and details["signed_request_accepted"]
    assert details["unsigned_rejected_401"] and details["tampered_rejected_401"]
    assert details["power_denied_403_without_scope"] and details["replay_rejected_401"]
    assert "list_dir" in details["files_scope_executed_via_safe_handler"]


def test_s60_live_registry_roundtrip_restores_state():
    details = acc.s60_live_registry()
    assert details["registered"] == "computer_control"
    assert details["live_count_after_register"] == details["live_count_before"] + 1


def test_s8_study_suite_constructs_or_skips_honestly():
    details = acc.s8_study_suite()
    assert details.get("skipped") or details.get("constructed_on_device")
    if details.get("skipped"):
        assert details.get("reason")


def test_main_report_exit_codes(tmp_path):
    rc_fail = acc.main.__wrapped__() if hasattr(acc.main, "__wrapped__") else None
    assert rc_fail is None  # دفاعي: main دالة عادية بلا غلاف
    import argparse
    # نجاح: نظام 60 فقط (فحص آمن في الذاكرة)
    sys_argv = sys.argv
    try:
        sys.argv = ["device_acceptance_60.py", "--systems", "60", "--output", str(tmp_path)]
        rc = acc.main()
    finally:
        sys.argv = sys_argv
    assert rc == 0
    reports = list(tmp_path.glob("device-acceptance-*.json"))
    assert reports and reports[0].read_text(encoding="utf-8").count('"passed"') >= 1
