# -*- coding: utf-8 -*-
"""اختبارات جلسات الأجهزة — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "lok_device_session.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("lok_device_session", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


T0 = "2026-12-17T10:00:00"
T1 = "2026-12-17T11:30:00"


def test_reserve_and_snapshot(mod):
    table = mod.DeviceSessionTable(ttl_seconds=3600)
    result = table.reserve("dev-1", "أحمد", T0)
    assert result == {"device_id": "dev-1", "user": "أحمد", "reserved": True}
    snapshot = table.snapshot()
    assert snapshot["count"] == 1
    assert snapshot["sessions"]["dev-1"] == {"user": "أحمد", "started_at": T0}


def test_double_reserve_same_user_rejected(mod):
    table = mod.DeviceSessionTable()
    table.reserve("dev-1", "أحمد", T0)
    with pytest.raises(mod.DeviceSessionError):
        table.reserve("dev-1", "أحمد", T1)


def test_double_reserve_other_user_rejected(mod):
    table = mod.DeviceSessionTable()
    table.reserve("dev-1", "أحمد", T0)
    with pytest.raises(mod.DeviceSessionError):
        table.reserve("dev-1", "سارة", T1)
    assert table.snapshot()["sessions"]["dev-1"]["user"] == "أحمد"


def test_release_rules(mod):
    table = mod.DeviceSessionTable()
    table.reserve("dev-1", "أحمد", T0)
    with pytest.raises(mod.DeviceSessionError):
        table.release("dev-1", "سارة")
    with pytest.raises(mod.DeviceSessionError):
        table.release("ghost", "أحمد")
    assert table.release("dev-1", "أحمد")["released"] is True
    assert table.snapshot()["count"] == 0
    with pytest.raises(mod.DeviceSessionError):
        table.release("dev-1", "أحمد")


def test_sweep_frees_expired_only(mod):
    table = mod.DeviceSessionTable(ttl_seconds=60)
    table.reserve("old", "أ", "2026-12-17T10:00:00")
    table.reserve("new", "ب", "2026-12-17T10:59:30")
    freed = table.sweep("2026-12-17T10:59:45")
    assert freed == ["old"]
    snapshot = table.snapshot()
    assert set(snapshot["sessions"]) == {"new"}


def test_ttl_validation(mod):
    for bad in (29, 0, -1, "ساعة", True, 10.5):
        with pytest.raises(mod.DeviceSessionError):
            mod.DeviceSessionTable(ttl_seconds=bad)


def test_reserve_validates_inputs(mod):
    table = mod.DeviceSessionTable()
    with pytest.raises(mod.DeviceSessionError):
        table.reserve("", "أحمد", T0)
    with pytest.raises(mod.DeviceSessionError):
        table.reserve("dev-1", "  ", T0)
    with pytest.raises(mod.DeviceSessionError):
        table.reserve("dev-1", "أحمد", "ليس طابعًا")


def test_sweep_validates_timestamp(mod):
    table = mod.DeviceSessionTable()
    with pytest.raises(mod.DeviceSessionError):
        table.sweep("bad")


def test_snapshot_sorted_deterministic(mod):
    table = mod.DeviceSessionTable()
    table.reserve("c-dev", "أ", T0)
    table.reserve("a-dev", "ب", T0)
    keys = list(table.snapshot()["sessions"].keys())
    assert keys == sorted(keys)
