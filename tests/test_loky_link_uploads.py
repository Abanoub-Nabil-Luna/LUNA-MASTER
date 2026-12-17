# -*- coding: utf-8 -*-
"""اختبارات مخزن رفع المرفقات العامة (نظام #21) — بلا شبكة ولا جهاز.

الصدق: اختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
التشغيل: python -m pytest tests/test_loky_link_uploads.py -q
"""
import base64
import json
import sys
import threading
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
for candidate in (REPO, REPO / "modules" / "study", REPO / "modules" / "core" / "integrations"):
    if str(candidate) not in sys.path:
        sys.path.insert(0, str(candidate))

from loky_link_uploads import (  # noqa: E402
    LinkUploadStore,
    UploadStoreError,
    sanitize_name,
    sniff_mime,
)

JPEG = b"\xff\xd8\xff" + b"J" * 50
PNG = b"\x89PNG\r\n\x1a\n" + b"P" * 50
PDF = b"%PDF-1.4\n" + b"D" * 50


def b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def store(tmp_path, name="uploads"):
    return LinkUploadStore(tmp_path / name)


# ---------- الحفظ الأساسي ----------

def test_save_jpeg_roundtrip(tmp_path):
    s = store(tmp_path)
    row = s.save(b64(JPEG), "image/jpeg", "لقطة شاشة.png", "dev-1")
    assert len(row["id"]) == 32
    assert row["mime"] == "image/jpeg"
    assert row["size"] == len(JPEG)
    assert row["name"] == "لقطة شاشة"
    assert row["device_id"] == "dev-1"
    # الملف موجود فعليًا بالمحتوى نفسه.
    stored = s.unread_path(row["id"])
    assert stored.read_bytes() == JPEG


def test_save_rejects_unsupported_mime(tmp_path):
    s = store(tmp_path)
    with pytest.raises(UploadStoreError):
        s.save(b64(b"hello"), "application/zip")


def test_save_rejects_not_base64(tmp_path):
    s = store(tmp_path)
    with pytest.raises(UploadStoreError):
        s.save("not base64 @@@", "image/jpeg")
    with pytest.raises(UploadStoreError):
        s.save("", "image/jpeg")
    with pytest.raises(UploadStoreError):
        s.save(None, "image/jpeg")


def test_save_rejects_magic_mismatch(tmp_path):
    s = store(tmp_path)
    with pytest.raises(UploadStoreError):
        # نصرح jpeg لكن المحتوى PNG.
        s.save(b64(PNG), "image/jpeg")
    with pytest.raises(UploadStoreError):
        # محتوى عشوائي بلا توقيع معروف.
        s.save(b64(b"random bytes"), "image/png")


def test_save_rejects_oversize(tmp_path):
    s = store(tmp_path)
    big = b"\xff\xd8\xff" + b"x" * (4 * 1024 * 1024)
    with pytest.raises(UploadStoreError):
        s.save(b64(big), "image/jpeg")


def test_save_rejects_long_device_id(tmp_path):
    s = store(tmp_path)
    with pytest.raises(UploadStoreError):
        s.save(b64(JPEG), "image/jpeg", device_id="d" * 65)


# ---------- الدفعة ----------

def test_save_batch_orders_and_limits(tmp_path):
    s = store(tmp_path)
    items = [
        {"b64": b64(JPEG), "mime": "image/jpeg", "name": "أول"},
        {"b64": b64(PNG), "mime": "image/png"},
        {"b64": b64(PDF), "mime": "application/pdf", "name": "تقرير.pdf"},
    ]
    rows = s.save_batch(items, "dev-2")
    assert len(rows) == 3
    assert rows[0]["name"] == "أول"
    assert rows[2]["mime"] == "application/pdf"


def test_save_batch_rejects_empty_and_overflow(tmp_path):
    s = store(tmp_path)
    with pytest.raises(UploadStoreError):
        s.save_batch([])
    items = [{"b64": b64(JPEG), "mime": "image/jpeg"}] * 5
    with pytest.raises(UploadStoreError):
        s.save_batch(items)


def test_save_batch_rejects_bad_element(tmp_path):
    s = store(tmp_path)
    with pytest.raises(UploadStoreError):
        s.save_batch(["not-a-dict"])
    with pytest.raises(UploadStoreError):
        s.save_batch([{"b64": "bad @@", "mime": "image/jpeg"}])


# ---------- الفهرس والقراءة ----------

def test_recent_newest_first_and_limit(tmp_path):
    s = store(tmp_path)
    for i in range(5):
        s.save(b64(JPEG), "image/jpeg", "صورة " + str(i))
    rows = s.recent(limit=3)
    assert len(rows) == 3
    assert rows[0]["name"] == "صورة 4"
    assert [r["name"] for r in s.recent(limit=10)] == ["صورة 4", "صورة 3", "صورة 2", "صورة 1", "صورة 0"]


def test_recent_mime_filter(tmp_path):
    s = store(tmp_path)
    s.save(b64(JPEG), "image/jpeg", "a")
    s.save(b64(PDF), "application/pdf", "b")
    s.save(b64(PNG), "image/png", "c")
    rows = s.recent(mime="application/pdf")
    assert [r["name"] for r in rows] == ["b"]


def test_recent_limit_bounds(tmp_path):
    s = store(tmp_path)
    s.save(b64(JPEG), "image/jpeg")
    assert len(s.recent(limit=0)) == 1
    assert len(s.recent(limit=9999)) == 1
    assert len(s.recent(limit="x")) == 1


def test_get_meta_validates_id(tmp_path):
    s = store(tmp_path)
    with pytest.raises(UploadStoreError):
        s.get_meta("../evil")
    with pytest.raises(UploadStoreError):
        s.get_meta("z" * 32)
    assert s.get_meta("0" * 32) is None


def test_unread_path_missing_file_raises(tmp_path):
    s = store(tmp_path)
    row = s.save(b64(JPEG), "image/jpeg")
    (s.files / (row["id"] + ".jpg")).unlink()
    with pytest.raises(UploadStoreError):
        s.unread_path(row["id"])


# ---------- المتانة ----------

def test_corrupt_index_lines_skipped(tmp_path):
    s = store(tmp_path)
    keep = s.save(b64(JPEG), "image/jpeg", "سليم")
    with open(s.index, "a", encoding="utf-8") as handle:
        handle.write("{broken\n")
        handle.write("\n")
    rows = s.recent()
    assert [r["id"] for r in rows] == [keep["id"]]


def test_concurrent_saves_all_indexed(tmp_path):
    s = store(tmp_path)

    def worker(i):
        s.save(b64(JPEG), "image/jpeg", "م" + str(i))

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(s.recent(limit=200)) == 8


def test_reopen_sees_history(tmp_path):
    s = store(tmp_path)
    row = s.save(b64(JPEG), "image/jpeg", "محفوظ")
    reopened = LinkUploadStore(tmp_path / "uploads")
    assert reopened.get_meta(row["id"])["name"] == "محفوظ"


# ---------- أدوات مساعدة ----------

def test_sniff_mime_variants():
    assert sniff_mime(JPEG) == "image/jpeg"
    assert sniff_mime(PNG) == "image/png"
    assert sniff_mime(b"RIFF####WEBP") == "image/webp"
    assert sniff_mime(PDF) == "application/pdf"
    assert sniff_mime(b"") is None
    assert sniff_mime(b"??") is None


def test_sanitize_name_strips_dangerous():
    assert sanitize_name("../../etc/passwd") == "_etcpasswd"
    assert sanitize_name("...") == ""
    assert sanitize_name("  ملف\u200f خطير.pdf  ") == "ملف خطير.pdf"
    assert sanitize_name("") == ""
    assert sanitize_name(None) == ""
    assert len(sanitize_name("ط" * 500)) <= 80


def test_index_is_jsonl(tmp_path):
    s = store(tmp_path)
    s.save(b64(JPEG), "image/jpeg", "س1")
    s.save(b64(PDF), "application/pdf", "س2")
    lines = [json.loads(line) for line in s.index.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(lines) == 2
    assert lines[0]["name"] == "س1"
    assert lines[1]["mime"] == "application/pdf"
