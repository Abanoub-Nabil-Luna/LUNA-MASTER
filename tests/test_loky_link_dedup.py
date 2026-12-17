# -*- coding: utf-8 -*-
"""اختبارات إزالة التكرار (pytest)."""

import pytest

from modules.core.loky_link_event_bus import Event  # noqa: F401  (توثيق الربط)
from modules.core.loky_link_dedup import EventDeduper


def test_fresh_then_duplicate_within_window():
    d = EventDeduper(window_seconds=60)
    v1 = d.check("sync", "started", "n=5", now=0.0)
    assert v1.fresh
    v2 = d.check("sync", "started", "n=5", now=30.0)
    assert not v2.fresh
    assert v2.duplicates_seen == 1


def test_after_window_fresh_again():
    d = EventDeduper(window_seconds=60)
    d.check("sync", "started", "x", now=0.0)
    v = d.check("sync", "started", "x", now=60.0)
    assert v.fresh


def test_different_payload_not_duplicate():
    d = EventDeduper()
    assert d.check("sync", "k", "a", 0.0).fresh
    assert d.check("sync", "k", "b", 0.0).fresh


def test_fingerprint_stable_and_distinct():
    f1 = EventDeduper.fingerprint("sync", "k", "p")
    f2 = EventDeduper.fingerprint("sync", "k", "p")
    f3 = EventDeduper.fingerprint("sync", "k", "q")
    assert f1 == f2 and f1 != f3 and len(f1) == 8


def test_cap_evicts_oldest():
    d = EventDeduper(max_entries=2)
    d.check("a", "k", "1", 0.0)
    d.check("b", "k", "2", 0.0)
    d.check("c", "k", "3", 0.0)
    assert d.tracked() == 2
    # الأقدم (a) حُذف: يعود جديدًا
    assert d.check("a", "k", "1", 1.0).fresh


def test_dropped_counter_and_reset():
    d = EventDeduper()
    d.check("x", "k", "p", 0.0)
    d.check("x", "k", "p", 1.0)
    d.check("x", "k", "p", 2.0)
    assert d.dropped_count() == 2
    d.reset()
    assert d.dropped_count() == 0 and d.tracked() == 0


def test_bad_config():
    with pytest.raises(ValueError):
        EventDeduper(window_seconds=0)
    with pytest.raises(ValueError):
        EventDeduper(max_entries=0)
