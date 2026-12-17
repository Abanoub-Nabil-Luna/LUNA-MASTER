# -*- coding: utf-8 -*-
"""اختبارات تحقق السلامة (pytest)."""

from modules.core.loky_link_data_integrity import check_integrity


def test_healthy_database():
    items = {"k1": "signature_key", "m1": "message"}
    refs = {"r1": "k1", "r2": "m1"}
    report = check_integrity(items, refs, {"r1": "signature_key", "r2": "normal"})
    assert report.healthy
    assert report.dead_refs == []
    assert report.orphans == []
    assert report.summary().startswith("القاعدة سليمة")


def test_dead_critical_ref_breaks_health():
    items = {"m1": "message"}
    refs = {"r1": "ghost_key"}
    report = check_integrity(items, refs, {"r1": "signature_key"})
    assert not report.healthy
    assert report.dead_refs == [("r1", "signature_key")]
    assert report.summary().startswith("قاعدة متضررة")


def test_dead_normal_ref_keeps_health():
    report = check_integrity({"m1": "message"}, {"r1": "ghost"}, {"r1": "normal"})
    assert report.healthy
    assert report.dead_refs == [("r1", "normal")]


def test_orphans_counted():
    items = {"a": "message", "b": "message", "c": "message"}
    refs = {"r": "b"}
    report = check_integrity(items, refs)
    assert report.orphans == ["a", "c"]
    assert report.items_total == 3 and report.refs_total == 1


def test_empty_database():
    report = check_integrity({}, {})
    assert report.healthy and report.items_total == 0
