# -*- coding: utf-8 -*-
"""اختبارات مزيل تكرار الأحداث — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "loky_event_deduper.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("loky_event_deduper", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def event(etype="click", key="زر-حفظ", ts="2026-12-17T10:00:02"):
    return {"type": etype, "key": key, "ts": ts}


def test_identical_event_within_window_is_duplicate(mod):
    deduper = mod.EventDeduper(window_seconds=5)
    first = deduper.admit(event(ts="2026-12-17T10:00:02"))
    second = deduper.admit(event(ts="2026-12-17T10:00:04"))
    assert first["admitted"] is True
    assert second["admitted"] is False
    assert second["digest"] == first["digest"]


def test_same_event_after_window_is_admitted(mod):
    deduper = mod.EventDeduper(window_seconds=5)
    deduper.admit(event(ts="2026-12-17T10:00:02"))
    later = deduper.admit(event(ts="2026-12-17T10:00:08"))
    assert later["admitted"] is True


def test_different_keys_never_collide(mod):
    deduper = mod.EventDeduper(window_seconds=5)
    a = deduper.admit(event(key="أ", ts="2026-12-17T10:00:02"))
    b = deduper.admit(event(key="ب", ts="2026-12-17T10:00:02"))
    assert a["admitted"] and b["admitted"]
    assert a["digest"] != b["digest"]


def test_fingerprint_deterministic(mod):
    fp1 = mod.fingerprint(event(ts="2026-12-17T10:00:02"), 5)
    fp2 = mod.fingerprint(event(ts="2026-12-17T10:00:02"), 5)
    assert fp1.digest == fp2.digest and fp1.bucket == fp2.bucket


def test_fingerprint_validation(mod):
    with pytest.raises(mod.DedupError):
        mod.fingerprint({"key": "x", "ts": "2026-12-17T10:00:00"}, 5)
    with pytest.raises(mod.DedupError):
        mod.fingerprint({"type": "click", "ts": "2026-12-17T10:00:00"}, 5)
    with pytest.raises(mod.DedupError):
        mod.fingerprint({"type": "click", "key": "x", "ts": "تالف"}, 5)
    with pytest.raises(mod.DedupError):
        mod.fingerprint(event(), 0)
    with pytest.raises(mod.DedupError):
        mod.fingerprint("ليس خريطة", 5)


def test_admit_all_summary(mod):
    deduper = mod.EventDeduper(window_seconds=5)
    batch = [
        event(ts="2026-12-17T10:00:02"),
        event(ts="2026-12-17T10:00:03"),  # مكرر
        event(key="آخر", ts="2026-12-17T10:00:03"),
        event(ts="2026-12-17T10:00:09"),  # بعد المهلة
    ]
    report = deduper.admit_all(batch)
    assert report == {"admitted": 3, "duplicates": 1, "total": 4}
    assert deduper.seen_count() == 3


def test_deduper_window_validation(mod):
    for bad in (0, -2, "خمس", True, 1.5):
        with pytest.raises(mod.DedupError):
            mod.EventDeduper(window_seconds=bad)


def test_bucket_alignment_identical_for_close_timestamps(mod):
    fp1 = mod.fingerprint(event(ts="2026-12-17T10:00:00"), 10)
    fp2 = mod.fingerprint(event(ts="2026-12-17T10:00:09"), 10)
    assert fp1.bucket == fp2.bucket
    fp3 = mod.fingerprint(event(ts="2026-12-17T10:00:10"), 10)
    assert fp3.bucket != fp1.bucket
