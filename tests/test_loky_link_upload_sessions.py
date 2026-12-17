# -*- coding: utf-8 -*-
"""اختبارات سجل جلسات الرفع — pytest محلي خالص."""

import pytest

from modules.core.loky_link_upload_sessions import (
    UploadSessionLog,
    UploadSessionLogError,
)


def test_open_and_close():
    log = UploadSessionLog()
    log.open("s1", "صورة.png", 1000, 100)
    assert log.find("s1")["result"] == ""
    assert log.close("s1", "ok", 1000, 200) is True
    assert log.find("s1")["result"] == "ok"
    assert log.find("s1")["ended_ts"] == 200
    assert log.close("s1", "ok", 1000, 300) is False  # مغلقة مسبقًا
    assert log.close("ghost", "ok", 1, 1) is False


def test_validation():
    log = UploadSessionLog()
    with pytest.raises(UploadSessionLogError):
        log.open("", "a.png", 10, 1)
    with pytest.raises(UploadSessionLogError):
        log.open("s1", "", 10, 1)
    with pytest.raises(UploadSessionLogError):
        log.open("s1", "a.png", 0, 1)
    log.open("s1", "a.png", 10, 1)
    with pytest.raises(UploadSessionLogError):
        log.open("s1", "a.png", 10, 2)  # مكرر
    with pytest.raises(UploadSessionLogError):
        log.close("s1", "bogus", 5, 5)
    with pytest.raises(UploadSessionLogError):
        log.close("s1", "ok", 11, 5)  # أكثر من الإجمالي
    with pytest.raises(UploadSessionLogError):
        log.close("s1", "ok", -1, 5)


def test_stats_and_capacity():
    log = UploadSessionLog(capacity=10)
    for i in range(12):
        log.open("s" + str(i), "f.jpg", 10, i)
        log.close("s" + str(i), "ok" if i % 2 == 0 else "failed", 10, i + 1)
    assert len(log._rows) == 10  # قُصّ الأقدمين
    st = log.stats()
    assert st["total"] == 10
    assert st["ok"] == 5 and st["failed"] == 5
    assert st["open"] == 0
    recent = log.recent(3)
    assert len(recent) == 3
    assert recent[0]["id"] == "s11"


def test_partial_sent():
    log = UploadSessionLog()
    log.open("s1", "v.ogg", 100, 1)
    log.close("s1", "failed", 40, 2)  # فشل بعد 40 بايت
    row = log.find("s1")
    assert row["sent_bytes"] == 40
    log2 = UploadSessionLog()
    log2.open("s2", "v.ogg", 100, 1)
    log2.close("s2", "cancelled", 0, 2)
    assert log2.find("s2")["result"] == "cancelled"
    with pytest.raises(UploadSessionLogError):
        UploadSessionLog(capacity=5)
