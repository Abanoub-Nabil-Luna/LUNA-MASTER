# -*- coding: utf-8 -*-
"""اختبارات تقارير البطارية وسياسة الخفض (نظام #21) — بلا شبكة.

الصدق: اختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
التشغيل: python -m pytest tests/test_loky_link_battery.py -q
"""
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
for candidate in (REPO, REPO / "modules" / "study", REPO / "modules" / "core" / "integrations"):
    if str(candidate) not in sys.path:
        sys.path.insert(0, str(candidate))

from loky_link_battery import (  # noqa: E402
    BatteryReportError,
    CompanionBatteryRegistry,
    chunk_bytes,
    classify,
    interval_seconds,
)


# ---------- التصنيف النقي ----------

def test_classify_matrix():
    assert classify(80, True, False) == "full"      # شاحن
    assert classify(5, True, True) == "full"        # الشاحن يعلو كل شيء
    assert classify(50, False, True) == "heavy"     # توفير طاقة
    assert classify(9, False, False) == "silence"   # شبه ميت
    assert classify(10, False, False) == "throttled"
    assert classify(25, False, False) == "throttled"
    assert classify(26, False, False) == "full"
    assert classify(100, False, False) == "full"


def test_classify_rejects_bad_percent():
    for bad in (-1, 101, "x", None):
        with pytest.raises(BatteryReportError):
            classify(bad, False, False)


def test_levels_have_policy_values():
    for level in ("full", "throttled", "heavy", "silence"):
        assert interval_seconds(level) >= 0
        assert chunk_bytes(level) >= 0
    assert interval_seconds("full") < interval_seconds("throttled")
    assert interval_seconds("throttled") == interval_seconds("heavy")
    assert chunk_bytes("full") > chunk_bytes("throttled") > chunk_bytes("heavy")
    with pytest.raises(BatteryReportError):
        interval_seconds("bogus")
    with pytest.raises(BatteryReportError):
        chunk_bytes("bogus")


# ---------- السجل ----------

def registry(tmp_path):
    return CompanionBatteryRegistry(tmp_path / "base")


def test_update_returns_policy_row(tmp_path):
    reg = registry(tmp_path)
    row = reg.update("dev-1", 20, False, False)
    assert row["level"] == "throttled"
    assert row["percent"] == 20
    assert row["charging"] is False
    policy = reg.policy_for("dev-1")
    assert policy["known"] is True
    assert policy["interval_seconds"] == 15 * 60
    assert policy["chunk_bytes"] == 128 * 1024


def test_unknown_device_gets_full_policy(tmp_path):
    reg = registry(tmp_path)
    policy = reg.policy_for("ghost")
    assert policy == {"level": "full", "interval_seconds": 5 * 60,
                      "chunk_bytes": 512 * 1024, "known": False}


def test_invalid_device_id_rejected(tmp_path):
    reg = registry(tmp_path)
    with pytest.raises(BatteryReportError):
        reg.update("../evil", 50, False, False)
    with pytest.raises(BatteryReportError):
        reg.update("", 50, False, False)
    with pytest.raises(BatteryReportError):
        reg.update("d" * 65, 50, False, False)


def test_invalid_percent_rejected_in_update(tmp_path):
    reg = registry(tmp_path)
    with pytest.raises(BatteryReportError):
        reg.update("dev-1", 150, False, False)
    with pytest.raises(BatteryReportError):
        reg.update("dev-1", "x", False, False)


def test_last_snapshot_wins(tmp_path):
    reg = registry(tmp_path)
    reg.update("dev-1", 20, False, False)
    reg.update("dev-1", 90, True, False)
    assert reg.get("dev-1")["level"] == "full"


def test_multiple_devices_isolated(tmp_path):
    reg = registry(tmp_path)
    reg.update("a", 10, False, False)
    reg.update("b", 90, True, False)
    assert reg.policy_for("a")["level"] == "silence"
    assert reg.policy_for("b")["level"] == "full"
    assert reg.size() == 2


def test_max_devices_evicts_oldest(tmp_path):
    reg = CompanionBatteryRegistry(tmp_path / "base", max_devices=2)
    reg.update("a", 50, False, False)
    reg.update("b", 50, False, False)
    reg.update("c", 50, False, False)  # يطرد الأقدم "a"
    assert reg.size() == 2
    assert reg.get("a") is None


def test_max_devices_bounds(tmp_path):
    for bad in (0, 257):
        with pytest.raises(ValueError):
            CompanionBatteryRegistry(tmp_path / ("x" + str(bad)), max_devices=bad)


def test_persistence_across_reopen(tmp_path):
    reg = registry(tmp_path)
    reg.update("dev-9", 15, False, False)
    reopened = CompanionBatteryRegistry(tmp_path / "base")
    assert reopened.policy_for("dev-9")["level"] == "throttled"


def test_file_is_valid_json(tmp_path):
    reg = registry(tmp_path)
    reg.update("dev-1", 30, False, False)
    data = json.loads((tmp_path / "base" / "companion-battery.json").read_text(encoding="utf-8"))
    assert data["dev-1"]["level"] == "throttled"


def test_corrupt_file_falls_back_empty(tmp_path):
    reg = registry(tmp_path)
    reg.file.write_text("{broken", encoding="utf-8")
    assert reg.size() == 0
    assert reg.get("dev-1") is None
