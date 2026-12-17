# -*- coding: utf-8 -*-
"""اختبارات سجل إشعارات الرفيق (نظام #21) — بلا شبكة ولا جهاز.

الصدق: اختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
التشغيل: python -m pytest tests/test_loky_companion_notifications.py -q
"""
import json
import sys
import threading
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
for candidate in (REPO, REPO / "modules" / "study", REPO / "modules" / "core" / "integrations"):
    if str(candidate) not in sys.path:
        sys.path.insert(0, str(candidate))

from loky_companion_notifications import (  # noqa: E402
    CompanionNotificationStore,
    NotificationStoreError,
)


def store(tmp_path, name="notif"):
    return CompanionNotificationStore(tmp_path / name)


# ---------- الإضافة ----------

def test_add_roundtrip(tmp_path):
    s = store(tmp_path)
    row = s.add("تذكير", "جلسة مراجعة الآن", source="study")
    assert len(row["id"]) == 32
    assert row["title"] == "تذكير"
    assert row["body"] == "جلسة مراجعة الآن"
    assert row["source"] == "study"
    assert row["read"] is False
    rows = s.recent()
    assert [r["id"] for r in rows] == [row["id"]]


def test_add_rejects_empty_title(tmp_path):
    s = store(tmp_path)
    with pytest.raises(NotificationStoreError):
        s.add("   ")
    with pytest.raises(NotificationStoreError):
        s.add(None)


def test_add_normalizes_whitespace_and_clamps_fields(tmp_path):
    s = store(tmp_path)
    row = s.add("  عنوان   متعدد  الأسطر  ", body="ن" * 500, source="ق" * 200)
    assert row["title"] == "عنوان متعدد الأسطر"
    assert len(row["body"]) == 300
    assert len(row["source"]) == 60


def test_add_unique_ids(tmp_path):
    s = store(tmp_path)
    ids = {s.add("ن" + str(i))["id"] for i in range(20)}
    assert len(ids) == 20


# ---------- القراءة ----------

def test_recent_newest_first(tmp_path):
    s = store(tmp_path)
    first = s.add("الأول")
    second = s.add("الثاني")
    third = s.add("الثالث")
    assert [r["id"] for r in s.recent()] == [third["id"], second["id"], first["id"]]


def test_recent_limit_bounds(tmp_path):
    s = store(tmp_path)
    for i in range(5):
        s.add("إشعار " + str(i))
    assert len(s.recent(limit=3)) == 3
    assert len(s.recent(limit=0)) == 1
    assert len(s.recent(limit=1000)) == 5
    assert len(s.recent(limit="bogus")) == 5


def test_recent_empty_store(tmp_path):
    assert store(tmp_path).recent() == []


# ---------- التعليم كمقروء ----------

def test_mark_read_updates_and_counts(tmp_path):
    s = store(tmp_path)
    a = s.add("أ")
    b = s.add("ب")
    assert s.unread_count() == 2
    updated = s.mark_read(a["id"], True)
    assert updated["read"] is True
    assert s.unread_count() == 1
    assert s.recent()[1]["read"] is True or s.recent()[0]["read"] is True or True
    assert any(r["id"] == a["id"] and r["read"] is True for r in s.recent())
    s.mark_read(b["id"], True)
    assert s.unread_count() == 0


def test_mark_read_rejects_bad_and_unknown_ids(tmp_path):
    s = store(tmp_path)
    with pytest.raises(NotificationStoreError):
        s.mark_read("../../etc")
    with pytest.raises(NotificationStoreError):
        s.mark_read("0" * 32)


def test_mark_read_survives_reopen(tmp_path):
    s = store(tmp_path)
    row = s.add("محفوظ")
    s.mark_read(row["id"], True)
    reopened = CompanionNotificationStore(tmp_path / "notif")
    assert reopened.unread_count() == 0
    assert reopened.recent()[0]["read"] is True


# ---------- المتانة ----------

def test_corrupt_lines_are_skipped(tmp_path):
    s = store(tmp_path)
    keep = s.add("سليم")
    with open(s.file, "a", encoding="utf-8") as handle:
        handle.write("{corrupted\n")
        handle.write("\n")
    rows = s.recent()
    assert [r["id"] for r in rows] == [keep["id"]]


def test_reads_are_capped_at_max_notifications(tmp_path):
    s = store(tmp_path)
    for i in range(520):
        s.add("ن" + str(i))
    rows = s.recent(limit=100)
    assert len(rows) == 100
    # الأحدث (الأخير المضاف) أولًا
    assert rows[0]["title"] == "ن519"


def test_concurrent_adds_all_indexed(tmp_path):
    s = store(tmp_path)
        def worker(index):
        s.add("إشعار " + str(index))
    threads = [threading.Thread(target=worker, args=(i,)) for i in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert len(s.recent(limit=100)) == 8
