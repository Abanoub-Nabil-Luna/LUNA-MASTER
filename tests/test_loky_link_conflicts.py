# -*- coding: utf-8 -*-
"""اختبارات سجل التعارضات (pytest)."""

import pytest

from modules.core.loky_link_conflicts import ConflictRegistry


def test_report_and_resolve_server():
    r = ConflictRegistry()
    r.report("i1", "title", "من الخادم", "من الرفيق", 100.0)
    assert r.unresolved_count() == 1
    e = r.resolve("i1", "title", use_server=True, at=200.0)
    assert e.resolution == "server"
    assert r.unresolved_count() == 0
    assert r.resolution_for("i1", "title") == "server"


def test_resolve_device():
    r = ConflictRegistry()
    r.report("i", "body", "س", "ر", 1.0)
    e = r.resolve("i", "body", use_server=False, at=2.0)
    assert e.resolution == "device"


def test_resolve_missing_or_done_fails():
    r = ConflictRegistry()
    assert r.resolve("ghost", "f", True, 0.0) is None
    r.report("i", "f", "س", "ر", 0.0)
    r.resolve("i", "f", True, 1.0)
    assert r.resolve("i", "f", True, 2.0) is None  # محسوم أصلًا


def test_duplicate_report_updates_not_duplicates():
    r = ConflictRegistry()
    r.report("i", "f", "ق1", "ق2", 1.0)
    r.report("i", "f", "ق3", "ق4", 2.0)
    assert r.size() == 1
    unresolved = r.unresolved()
    assert unresolved[0].server_value == "ق3" and unresolved[0].device_value == "ق4"


def test_reopened_after_resolution():
    r = ConflictRegistry()
    r.report("i", "f", "س", "ر", 1.0)
    r.resolve("i", "f", True, 2.0)
    e = r.report("i", "f", "س2", "ر2", 3.0)  # تعارض جديد بعد الحسم
    assert e.resolution == ""
    assert r.unresolved_count() == 1


def test_unresolved_sorted_by_detection():
    r = ConflictRegistry()
    r.report("b", "f", "س", "ر", 2.0)
    r.report("a", "f", "س", "ر", 1.0)
    assert [e.item_id for e in r.unresolved()] == ["a", "b"]


def test_cap_evicts_oldest():
    r = ConflictRegistry(max_entries=2)
    r.report("a", "f", "س", "ر", 1.0)
    r.report("b", "f", "س", "ر", 2.0)
    r.report("c", "f", "س", "ر", 3.0)
    assert r.size() == 2
    assert r.resolution_for("a", "f") == ""  # حُذف الأقدم


def test_invalid_report_rejected():
    r = ConflictRegistry()
    with pytest.raises(ValueError):
        r.report("", "f", "س", "ر", 0.0)
    with pytest.raises(ValueError):
        r.report("i", "", "س", "ر", 0.0)


def test_bad_cap_rejected():
    with pytest.raises(ValueError):
        ConflictRegistry(max_entries=0)
