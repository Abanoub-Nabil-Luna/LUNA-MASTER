# -*- coding: utf-8 -*-
"""اختبارات مخزن اللقطات (pytest)."""

import pytest

from modules.core.loky_link_snapshot_store import SnapshotStore, snapshot_fingerprint


def items_a() -> dict[str, tuple[float, str]]:
    return {"a": (1.0, "h1"), "b": (2.0, "h2")}


def items_b() -> dict[str, tuple[float, str]]:
    return {"a": (3.0, "h9")}


def test_save_load():
    st = SnapshotStore()
    snap = st.save("s1", items_a(), now=10.0)
    assert snap.size() == 2
    assert snap.fingerprint
    loaded = st.load("s1")
    assert loaded is not None and loaded.created_at == 10.0


def test_fingerprint_deterministic():
    f1 = snapshot_fingerprint(items_a())
    f2 = snapshot_fingerprint({"b": (2.0, "h2"), "a": (1.0, "h1")})
    f3 = snapshot_fingerprint(items_b())
    assert f1 == f2
    assert f1 != f3


def test_history_cap_evicts_oldest():
    st = SnapshotStore(max_history=2)
    st.save("s1", items_a(), 1.0)
    st.save("s2", items_b(), 2.0)
    st.save("s3", items_a(), 3.0)
    assert st.count() == 2
    assert st.load("s1") is None
    assert st.ids() == ["s2", "s3"]


def test_same_id_replaces_not_duplicates():
    st = SnapshotStore()
    st.save("s1", items_a(), 1.0)
    st.save("s1", items_b(), 2.0)
    assert st.count() == 1
    assert st.load("s1") is not None
    assert st.load("s1").size() == 1  # type: ignore[union-attr]


def test_latest_and_find():
    st = SnapshotStore()
    s1 = st.save("s1", items_a(), 1.0)
    st.save("s2", items_b(), 2.0)
    assert st.latest() is not None and st.latest().snap_id == "s2"  # type: ignore[union-attr]
    assert st.find_by_fingerprint(s1.fingerprint).snap_id == "s1"  # type: ignore[union-attr]
    assert st.find_by_fingerprint("deadbeefdeadbeef") is None


def test_delete():
    st = SnapshotStore()
    st.save("s1", items_a(), 1.0)
    assert st.delete("s1") is True
    assert st.delete("s1") is False
    assert st.count() == 0


def test_bad_id_rejected():
    with pytest.raises(ValueError):
        SnapshotStore().save("", items_a(), 0.0)
    with pytest.raises(ValueError):
        SnapshotStore(max_history=0)
