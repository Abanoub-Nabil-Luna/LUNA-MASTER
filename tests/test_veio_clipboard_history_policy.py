# -*- coding: utf-8 -*-
"""اختبارات سياسة تاريخ الحافظة — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "veio_clipboard_history_policy.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_clipboard_history_policy", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def policy(items=5, retention=3600):
    return mod.HistoryPolicy(max_items=items, retention_seconds=retention)


NOW = "2026-12-17T12:00:00"


def test_normal_text_kept(mod):
    assert policy().decide("نص عادي للنسخ") == {"action": "keep", "reason": ""}


def test_secret_dropped(mod):
    for secret in ("api_key = sk-123", "كلمة السر password=x", "Bearer abcdefghij", "-----BEGIN KEY"):
        decision = policy().decide(secret)
        assert decision["action"] == "drop", secret
        assert "سرًا" in decision["reason"]


def test_empty_and_non_string_dropped(mod):
    assert policy().decide("   ")["action"] == "drop"
    assert policy().decide("   ")["reason"] == "نص فارغ"
    with pytest.raises(ValueError):
        policy().decide(42)


def test_oversized_dropped(mod):
    small = mod.HistoryPolicy(max_item_bytes=10)
    assert small.decide("نص طويل جدًا عن سقف الحجم المسموح")["action"] == "drop"


def test_eviction_by_age(mod):
    entries = [
        {"ts": "2026-12-17T10:00:00", "text": "قديم"},
        {"ts": "2026-12-17T11:30:00", "text": "جديد"},
    ]
    report = policy(retention=3600).evict(entries, NOW)
    assert [entry["text"] for entry in report["kept"]] == ["جديد"]
    assert report["expired"][0]["text"] == "قديم"
    assert report["overflow"] == []


def test_eviction_by_count_oldest_first(mod):
    entries = [
        {"ts": f"2026-12-17T11:0{i}:00", "text": f"ع{i}"} for i in range(7)
    ]
    report = policy(items=4).evict(entries, NOW)
    assert len(report["kept"]) == 4
    assert [entry["text"] for entry in report["overflow"]] == ["ع0", "ع1", "ع2"]
    assert [entry["text"] for entry in report["kept"]] == ["ع3", "ع4", "ع5", "ع6"]


def test_eviction_validates_entries(mod):
    with pytest.raises(ValueError):
        policy().evict([{"text": "بلا طابع"}], NOW)
    with pytest.raises(ValueError):
        policy().evict([{"ts": "تالف"}], NOW)
    with pytest.raises(ValueError):
        policy().evict([{"ts": "2026-12-17T11:00:00"}], "ليس طابعًا")


def test_policy_validation(mod):
    for bad in (0, 1001, -5, "خمسون", True):
        with pytest.raises(ValueError):
            mod.HistoryPolicy(max_items=bad)
    for bad in (0, -1, "كثير"):
        with pytest.raises(ValueError):
            mod.HistoryPolicy(max_item_bytes=bad)
    for bad in (59, 0, -60, "ساعة", 3600.5):
        with pytest.raises(ValueError):
            mod.HistoryPolicy(retention_seconds=bad)


def test_decision_dataclass_shape(mod):
    payload = mod.HistoryDecision("keep", "").to_dict()
    assert set(payload) == {"action", "reason"}
