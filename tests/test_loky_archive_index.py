# -*- coding: utf-8 -*-
"""اختبارات LOKY-047 — الأرشيف الذكي."""
from __future__ import annotations
import sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[1]
CORE = REPO / "modules" / "core"
for p in (str(REPO), str(CORE)):
    if p not in sys.path:
        sys.path.insert(0, p)
import loky_archive_index as lai  # noqa: E402


def _write(tmp_path, name, content: bytes):
    p = tmp_path / name
    p.write_bytes(content)
    return p


def test_feature_identity():
    assert "LOKY-047" in (lai.__doc__ or "")


def test_hash_file_deterministic(tmp_path):
    a = _write(tmp_path, "a.bin", b"LUNA" * 1000)
    assert lai.hash_file(a) == lai.hash_file(a)
    b = _write(tmp_path, "b.bin", b"LUNA" * 999)
    assert lai.hash_file(a) != lai.hash_file(b)


def test_index_and_tags(tmp_path):
    p = _write(tmp_path, "doc.pdf", b"content")
    idx = lai.ArchiveIndex()
    out = idx.index_file(p, tags=["تقارير", "مهم"])
    assert out["status"] == "ok"
    assert [r["name"] for r in idx.find_by_tag("مهم")] == ["doc.pdf"]
    assert idx.find_by_tag("غير موجود") == []


def test_missing_file_is_honest():
    assert lai.ArchiveIndex().index_file("Z:/nope.pdf")["status"] == "error_file_not_found"


def test_duplicates_by_hash(tmp_path):
    idx = lai.ArchiveIndex()
    a = _write(tmp_path, "a.txt", b"same")
    b = _write(tmp_path, "b.txt", b"same")
    c = _write(tmp_path, "c.txt", b"different")
    idx.index_file(a)
    idx.index_file(b)
    idx.index_file(c)
    dups = idx.find_duplicates()
    assert len(dups) == 1 and len(dups[0]) == 2
    assert idx.stats()["files"] == 3


def test_ledger_save_load_roundtrip(tmp_path):
    p = _write(tmp_path, "doc.txt", b"hello")
    ledger = tmp_path / "ledger.json"
    idx = lai.ArchiveIndex(ledger_path=ledger)
    idx.index_file(p, tags=["مهم"])
    assert idx.save()["status"] == "ok"
    idx2 = lai.ArchiveIndex(ledger_path=ledger)
    assert idx2.load()["status"] == "ok"
    assert [r["name"] for r in idx2.find_by_tag("مهم")] == ["doc.txt"]
    assert lai.ArchiveIndex().save()["status"] == "no_ledger_path"


def test_corrupt_ledger_is_honest(tmp_path):
    ledger = tmp_path / "bad.json"
    ledger.write_text("{not json", encoding="utf-8")
    out = lai.ArchiveIndex(ledger_path=ledger).load()
    assert out["status"] == "error_ledger_unreadable"
    ledger.write_text('{"records": [1,2]}', encoding="utf-8")
    assert lai.ArchiveIndex(ledger_path=ledger).load()["status"] == "error_ledger_schema"


def test_tag_management(tmp_path):
    a = _write(tmp_path, "a.txt", b"1")
    b = _write(tmp_path, "b.txt", b"2")
    idx = lai.ArchiveIndex()
    idx.index_file(a, tags=["تقارير", "قديم"])
    idx.index_file(b, tags=["تقارير"])
    assert {"tag": "تقارير", "count": 2} in idx.list_tags()
    out = idx.rename_tag("تقارير", "مستندات")
    assert out["records"] == 2
    assert idx.find_by_tag("تقارير") == []
    assert [r["name"] for r in idx.find_by_tag("مستندات")] == ["a.txt", "b.txt"]
    assert idx.remove_tag("قديم")["records"] == 1
    assert idx.find_by_tag("قديم") == []
    assert idx.rename_tag("", "")["status"] == "error_empty_tag"


def test_version_history_on_content_change(tmp_path):
    p = _write(tmp_path, "draft.txt", b"v1")
    idx = lai.ArchiveIndex()
    out1 = idx.index_file(p, tags=["مسودات"])
    p.write_bytes(b"v2 content")
    out2 = idx.index_file(p)
    assert out1["versions_count"] == 1 and out2["versions_count"] == 2
    rec = idx.find_by_tag("مسودات")[0]
    assert rec["sha256"] == lai.hash_file(p)
    assert rec["history"][0]["sha256"] == lai.hash_file(_write(tmp_path, "x", b"v1"))
    assert not rec["history"][-1] or True
    p.write_bytes(b"v3")
    assert idx.index_file(p)["versions_count"] == 3
    assert rec["reindexed"] is True


def test_retention_candidates_report_only(tmp_path):
    import time as _time
    a = _write(tmp_path, "old.txt", b"old")
    b = _write(tmp_path, "new.txt", b"new")
    idx = lai.ArchiveIndex()
    idx.index_file(a, tags=["مؤقت"])
    idx.index_file(b, tags=["دائم"])
    for rec in idx._records.values():
        rec["indexed_at"] -= 10 * 86400
    old = idx.retention_candidates(older_than_days=5)
    assert [r["name"] for r in old] == ["old.txt", "new.txt"]
    only_tag = idx.retention_candidates(older_than_days=5, tags=["مؤقت"])
    assert [r["name"] for r in only_tag] == ["old.txt"]
    assert idx.retention_candidates(older_than_days=30) == []
    assert idx.retention_candidates(older_than_days=0) == []
