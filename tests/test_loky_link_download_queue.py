# -*- coding: utf-8 -*-
"""اختبارات pytest النقية لطابور التنزيلات."""
import pytest

from modules.core.loky_link_download_queue import DownloadQueue


def test_priority_order_in_queue():
    q = DownloadQueue(max_parallel=1)
    low = q.enqueue("att1", 8, 100)
    high = q.enqueue("att2", 0, 100)
    mid = q.enqueue("att3", 4, 100)
    assert q.pending_ids() == [high, mid, low]


def test_pump_respects_parallelism():
    q = DownloadQueue(max_parallel=2)
    for i in range(4):
        q.enqueue("att" + str(i), 5, 100)
    started = q.pump()
    assert len(started) == 2
    started2 = q.pump()
    assert started2 == []
    assert q.running_ids() == sorted(started)


def test_finish_frees_slot():
    q = DownloadQueue(max_parallel=1)
    t1 = q.enqueue("a", 1, 100)
    t2 = q.enqueue("b", 1, 100)
    q.pump()
    q.finish(t1, True)
    started = q.pump()
    assert started == [t2]
    assert q.status_of(t1) == "ok"


def test_finish_failure_with_note():
    q = DownloadQueue(max_parallel=1)
    t = q.enqueue("a", 1, 100)
    q.pump()
    q.finish(t, False, "disk_full")
    assert q.status_of(t) == "failed:disk_full"


def test_cancel_pending_only():
    q = DownloadQueue(max_parallel=1)
    t1 = q.enqueue("a", 1, 100)
    t2 = q.enqueue("b", 2, 100)
    q.pump()
    assert q.cancel(t2) is True
    assert q.status_of(t2) == "cancelled"
    assert q.cancel(t1) is False       # قيد التشغيل: لا إلغاء من الطابور
    assert q.cancel("t9999") is False


def test_enqueue_rules():
    q = DownloadQueue(max_pending=2)
    q.enqueue("a", 1, 10)
    q.enqueue("b", 1, 10)
    with pytest.raises(RuntimeError):
        q.enqueue("c", 1, 10)
    with pytest.raises(ValueError):
        q.enqueue("a", 11, 10)
    with pytest.raises(ValueError):
        q.enqueue("a", 1, 0)
    with pytest.raises(ValueError):
        q.enqueue("  ", 1, 10)


def test_progress_ratio():
    q = DownloadQueue(max_parallel=1)
    t = q.enqueue("a", 1, 200)
    q.pump()
    assert q.progress_ratio(t, 50) == 0.25
    assert q.progress_ratio(t, 500) == 1.0
    with pytest.raises(KeyError):
        q.progress_ratio("t9999", 1)


def test_validation():
    with pytest.raises(ValueError):
        DownloadQueue(max_parallel=0)
    with pytest.raises(ValueError):
        DownloadQueue(max_pending=0)
