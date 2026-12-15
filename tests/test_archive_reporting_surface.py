# -*- coding: utf-8 -*-
"""سطح التقارير للفهرس الذكي (الأنظمة 5 و49): stats وevents وlist_items.

يثبت أن التقارير تعرض الأرقام كما هي: حدّ الأحداث وفرزها الأحدث أولًا،
تصفية الوسوم والاستعلام والمنتهية، تجميع التكرارات، وبحث نص المحتوى
المفهرس — على قاعدة SQLite محلية بحامي محتوى وهمي حتمي.
"""
from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
CORE = REPO / "modules" / "core"
for candidate in (str(REPO), str(CORE)):
    if candidate not in sys.path:
        sys.path.insert(0, candidate)

import loky_archive_index as lai  # noqa: E402


class FakeContentProtector:
    """حامي حتمي للاختبار فقط — لا يستخدمه التطبيق أبدًا."""

    def protect(self, data: bytes) -> bytes:
        return b"test-protected:" + bytes(data)[::-1]

    def unprotect(self, data: bytes) -> bytes:
        prefix = b"test-protected:"
        if not data.startswith(prefix):
            raise ValueError("invalid test ciphertext")
        return data[len(prefix):][::-1]


def _write(tmp_path, name, content: bytes):
    path = tmp_path / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    return path


@pytest.fixture
def index(tmp_path):
    idx = lai.ArchiveIndex(tmp_path / "archive.sqlite3", content_protector=FakeContentProtector())
    yield idx
    idx.close()


def test_stats_reports_files_size_and_content_honestly(tmp_path, index):
    first = _write(tmp_path, "files/a.txt", b"AAA")
    second = _write(tmp_path, "files/b.bin", b"BBBB")
    index.index_file(first)
    index.index_file(second)
    text = "نص عربي مفهرس للبحث"
    index.index_content(first, text)

    stats = index.stats()
    assert stats["files"] == 2
    assert stats["total_size"] == 7
    assert stats["expired_files"] == 0
    assert stats["content_indexed_files"] == 1
    assert stats["indexed_text_chars"] == len(text)
    assert stats["content_protection_available"] is True


def test_stats_counts_expired_files_at_the_asked_now(tmp_path, index):
    index.set_retention_policy(1)
    path = _write(tmp_path, "report.txt", b"report")
    index.index_file(path)
    now = datetime.now(timezone.utc)
    assert index.stats(now=now)["expired_files"] == 0
    assert index.stats(now=now + timedelta(days=2))["expired_files"] == 1


def test_list_items_filters_by_tag_query_and_expiry(tmp_path, index):
    kept = _write(tmp_path, "files/kept-report.txt", b"kept")
    tagged = _write(tmp_path, "files/tagged.txt", b"tagged")
    index.set_retention_policy(1)
    index.index_file(kept, tags=["تقارير"])
    index.index_file(tagged, tags=["مذكرات"])
    now = datetime.now(timezone.utc)

    assert [item["name"] for item in index.list_items(tag="تقارير")] == ["kept-report.txt"]
    assert [item["name"] for item in index.list_items(query="TAGGED")] == ["tagged.txt"]
    assert index.list_items(include_expired=False, now=now + timedelta(days=2)) == []


def test_list_items_query_reaches_indexed_content_text(tmp_path, index):
    path = _write(tmp_path, "files/contract.pdf", b"%PDF-fake")
    index.index_file(path)
    text = "بنود العقد السري: الدفعة الثالثة"
    index.index_content(path, text)

    matches = index.list_items(query="الدفعة الثالثة")
    assert [item["name"] for item in matches] == ["contract.pdf"]
    assert matches[0]["content_indexed"] is True
    assert matches[0]["content_chars"] == len(text)


def test_events_returns_newest_first_with_bounded_limit(tmp_path, index):
    for name in ("a", "b", "c"):
        index.index_file(_write(tmp_path, f"files/{name}.txt", b"x"))

    all_events = index.events()
    assert len(all_events) == 3
    assert all_events[0]["seq"] > all_events[-1]["seq"]
    assert all_events[0]["event_type"] == "item_indexed"
    assert index.events(limit=2) == all_events[:2]
    assert len(index.events(limit=0)) == 1
    assert len(index.events(limit=5000)) == 3
    with pytest.raises(ValueError):
        index.events(limit=True)


def test_find_duplicates_groups_identical_files_only(tmp_path, index):
    first = _write(tmp_path, "files/copy-one.txt", b"same-bytes")
    second = _write(tmp_path, "files/copy-two.txt", b"same-bytes")
    unique = _write(tmp_path, "files/unique.txt", b"unique-bytes")
    for path in (first, second, unique):
        index.index_file(path)

    groups = index.find_duplicates()
    assert len(groups) == 1
    assert sorted(item["name"] for item in groups[0]) == ["copy-one.txt", "copy-two.txt"]
