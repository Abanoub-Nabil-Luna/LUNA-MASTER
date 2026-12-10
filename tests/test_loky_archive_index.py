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
