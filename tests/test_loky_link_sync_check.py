# -*- coding: utf-8 -*-
"""اختبارات فحص تزامن المزامنة (pytest)."""

import pytest

from modules.core.loky_link_sync_check import (
    MAX_DRIFT_ITEMS,
    SyncState,
    SyncStatus,
    catch_up_plan,
    compare,
    drift_percent,
    reference_hash_of,
)


def test_reference_hash_order_insensitive():
    h1 = reference_hash_of(["b", "a", "c"])
    h2 = reference_hash_of(["c", "a", "b"])
    h3 = reference_hash_of(["a", "b"])
    assert h1 == h2
    assert h1 != h3


def test_in_sync():
    ids = ["a", "b", "c"]
    s = SyncStatus(3, 100.0, reference_hash_of(ids))
    d = SyncStatus(3, 90.0, reference_hash_of(ids))
    assert compare(s, d) == SyncState.IN_SYNC
    assert catch_up_plan(s, d) == {"server_push": 0, "device_pull": 0}


def test_behind_simple():
    s = SyncStatus(55, 100.0, reference_hash_of(["a"]))
    d = SyncStatus(50, 90.0, reference_hash_of(["a"]))
    assert compare(s, d) == SyncState.BEHIND
    assert catch_up_plan(s, d) == {"server_push": 0, "device_pull": 5}


def test_device_ahead():
    s = SyncStatus(48, 100.0, reference_hash_of(["a"]))
    d = SyncStatus(50, 90.0, reference_hash_of(["a"]))
    assert compare(s, d) == SyncState.BEHIND
    assert catch_up_plan(s, d) == {"server_push": 2, "device_pull": 0}


def test_diverged_same_count():
    s = SyncStatus(10, 100.0, "hash-AAAA")
    d = SyncStatus(10, 90.0, "hash-BBBB")
    assert compare(s, d) == SyncState.DIVERGED


def test_diverged_huge_diff():
    s = SyncStatus(500, 100.0, "h1")
    d = SyncStatus(10, 90.0, "h1")
    assert compare(s, d) == SyncState.DIVERGED


def test_boundary_drift():
    # فرق = السقف بالضبط: متخلف (ليس منحرفًا)
    s = SyncStatus(MAX_DRIFT_ITEMS + 10, 100.0, "h")
    d = SyncStatus(10, 90.0, "h")
    assert compare(s, d) == SyncState.BEHIND
    # فرق = السقف + 1: منحرف
    s2 = SyncStatus(MAX_DRIFT_ITEMS + 11, 100.0, "h")
    assert compare(s2, d) == SyncState.DIVERGED


def test_negative_counts_rejected():
    s = SyncStatus(-1, 0.0, "h")
    d = SyncStatus(0, 0.0, "h")
    with pytest.raises(ValueError):
        compare(s, d)


def test_drift_percent_bounds():
    assert drift_percent(SyncStatus(0, 0, "h"), SyncStatus(0, 0, "h")) == 0
    assert drift_percent(SyncStatus(100, 0, "h"), SyncStatus(50, 0, "h")) == 50
    assert drift_percent(SyncStatus(1000, 0, "h"), SyncStatus(10, 0, "h")) == 100
