# -*- coding: utf-8 -*-
"""اختبارات تتبع الملفات الأخيرة — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "veio_recent_files_tracker.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_recent_files_tracker", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


TS = "2026-12-17T10:00:0{}"


def tracker(limit=5):
    return mod.RecentTracker(limit=limit)


def test_order_newest_first(mod):
    t = tracker()
    t.record_open("أ.py", TS.format(1))
    t.record_open("ب.py", TS.format(2))
    snap = t.snapshot()
    assert [entry["path"] for entry in snap] == ["ب.py", "أ.py"]


def test_reopen_promotes_and_dedupes(mod):
    t = tracker()
    t.record_open("أ.py", TS.format(1))
    t.record_open("ب.py", TS.format(2))
    result = t.record_open("أ.py", TS.format(3))
    assert result["reopened"] is True and result["size"] == 2
    assert [entry["path"] for entry in t.snapshot()] == ["أ.py", "ب.py"]


def test_reopen_updates_timestamp(mod):
    t = tracker()
    t.record_open("أ.py", TS.format(1))
    t.record_open("أ.py", TS.format(9))
    assert t.snapshot()[0]["opened_at"] == TS.format(9)


def test_eviction_oldest_first_with_log(mod):
    t = tracker(limit=3)
    for index in range(4):
        t.record_open(f"م{index}.py", TS.format(index))
    snap = t.snapshot()
    assert [entry["path"] for entry in snap] == ["م3.py", "م2.py", "م1.py"]
    assert t.evicted_paths() == ["م0.py"]


def test_rank_of(mod):
    t = tracker()
    t.record_open("أ.py", TS.format(1))
    t.record_open("ب.py", TS.format(2))
    assert t.rank_of("ب.py") == 1 and t.rank_of("أ.py") == 2
    with pytest.raises(mod.TrackerError):
        t.rank_of("غائب.py")


def test_validation(mod):
    t = tracker()
    for bad in ("", "   ", 42, None):
        with pytest.raises(mod.TrackerError):
            t.record_open(bad, TS.format(1))
    with pytest.raises(mod.TrackerError):
        t.record_open("x.py", "تالف")
    for bad_limit in (0, -1, 201, "عشرون", True):
        with pytest.raises(mod.TrackerError):
            mod.RecentTracker(limit=bad_limit)


def test_limit_boundary_200(mod):
    t = mod.RecentTracker(limit=200)
    t.record_open("x.py", TS.format(0))
    assert t.snapshot()[0]["path"] == "x.py"


def test_snapshot_shapes(mod):
    t = tracker()
    t.record_open("أ.py", TS.format(0))
    entry = t.snapshot()[0]
    assert set(entry) == {"path", "opened_at"}
