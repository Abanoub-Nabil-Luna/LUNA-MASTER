# -*- coding: utf-8 -*-
"""اختبارات خنق المزامنة — pytest محلي خالص."""

import pytest

from modules.core.loky_link_sync_throttle import SyncThrottle


def test_first_run_and_interval():
    t = SyncThrottle(base_interval_ms=1000)
    assert t.can_run("messages", 0) is True
    t.mark_run("messages", 0)
    assert t.can_run("messages", 999) is False
    assert t.wait_ms("messages", 500) == 500
    assert t.can_run("messages", 1000) is True
    assert t.wait_ms("messages", 1000) == 0


def test_backoff_and_recover():
    t = SyncThrottle(base_interval_ms=1000)
    t.mark_run("attachments", 0)
    assert t.mark_failure("attachments") == 2000
    assert t.mark_failure("attachments") == 4000
    assert t.failure_count("attachments") == 2
    assert t.current_interval("attachments") == 4000
    assert t.mark_success("attachments") == 1000
    assert t.failure_count("attachments") == 0


def test_backoff_cap():
    t = SyncThrottle(base_interval_ms=200_000)
    assert t.mark_failure("settings") == 300_000  # سقف لا مضاعفة
    t2 = SyncThrottle(base_interval_ms=1000)
    cur = 1000
    for _ in range(12):
        cur = t2.mark_failure("sync")
    assert cur == 300_000


def test_kinds_independent_and_validation():
    t = SyncThrottle(base_interval_ms=1000)
    t.mark_run("messages", 0)
    assert t.can_run("attachments", 0) is True  # نوع مستقل
    with pytest.raises(ValueError):
        SyncThrottle(base_interval_ms=100)
    with pytest.raises(ValueError):
        SyncThrottle(base_interval_ms="خمس")
