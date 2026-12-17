# -*- coding: utf-8 -*-
"""اختبارات لقطات حالة الجلسة — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "loky_session_snapshot.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("loky_session_snapshot", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_digest_deterministic_and_key_order_free(mod):
    snap1 = mod.make_snapshot({"أ": 1, "ب": "نص"})
    snap2 = mod.make_snapshot({"ب": "نص", "أ": 1})
    assert snap1.digest == snap2.digest
    assert list(snap1.values.keys()) == ["أ", "ب"]


def test_different_values_different_digest(mod):
    snap1 = mod.make_snapshot({"counter": 1})
    snap2 = mod.make_snapshot({"counter": 2})
    assert snap1.digest != snap2.digest


def test_allowed_value_types(mod):
    snap = mod.make_snapshot({"نص": "قيمة", "عدد": 7, "عشري": 1.5, "بولي": True})
    assert snap.values["بولي"] is True


def test_rejects_nested_and_bad_types(mod):
    with pytest.raises(mod.SnapshotError):
        mod.make_snapshot({"متداخل": {"داخلي": 1}})
    with pytest.raises(mod.SnapshotError):
        mod.make_snapshot({"قائمة": [1, 2]})
    with pytest.raises(mod.SnapshotError):
        mod.make_snapshot({"لاشيء": None})
    with pytest.raises(mod.SnapshotError):
        mod.make_snapshot({"عشري": float("nan")})


def test_rejects_empty_and_blank_keys(mod):
    with pytest.raises(mod.SnapshotError):
        mod.make_snapshot({})
    with pytest.raises(mod.SnapshotError):
        mod.make_snapshot({"  ": 1})


def test_compare_full_diff(mod):
    before = mod.make_snapshot({"أ": 1, "ب": 2, "ج": 3})
    after = mod.make_snapshot({"ب": 9, "ج": 3, "د": 4})
    diff = mod.compare_snapshots(before, after)
    assert diff == {"added": ["د"], "removed": ["أ"], "changed": ["ب"], "same": False}


def test_compare_same_snapshot(mod):
    snap = mod.make_snapshot({"أ": 1})
    diff = mod.compare_snapshots(snap, snap)
    assert diff == {"added": [], "removed": [], "changed": [], "same": True}


def test_compare_requires_snapshots(mod):
    with pytest.raises(mod.SnapshotError):
        mod.compare_snapshots({"أ": 1}, mod.make_snapshot({"أ": 1}))


def test_bool_int_distinction_in_changed(mod):
    before = mod.make_snapshot({"حالة": 1})
    after = mod.make_snapshot({"حالة": True})
    diff = mod.compare_snapshots(before, after)
    assert diff["changed"] == ["حالة"]


def test_dict_shape(mod):
    snap = mod.make_snapshot({"أ": 1})
    assert set(snap.to_dict()) == {"values", "digest"}
