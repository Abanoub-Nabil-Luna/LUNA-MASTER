"""Catalog feature: LOKY-047 (الأرشيف الذكي).

فهرس أرشيف محلي: توثيق الملفات (حجم، بصمة SHA-256، وسوم) وبحث بالوسم
وكشف التكرار بالبصمة — فهرسة فقط: لا نقل ولا حذف ولا لمس للملفات
(تنظيم التنزيلات الموجود يبقى هو المتحرك الوحيد).
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path

FEATURE_ID = "LOKY-047"
FEATURE_NAME = "الأرشيف الذكي"

CHUNK = 1 << 20


def hash_file(path, chunk_size: int = CHUNK) -> str:
    """بصمة SHA-256 بقراءة مجزأة — ملف كبير لا يُحمَّل كله في الذاكرة."""
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        while True:
            block = fh.read(chunk_size)
            if not block:
                break
            digest.update(block)
    return digest.hexdigest()


class ArchiveIndex:
    """فهرس قراءة فقط للملفات — الحذف والنقل خارج نطاق هذه الوحدة عمدًا."""

    def __init__(self):
        self._records: dict = {}

    def index_file(self, path, *, sha256=None, tags=None) -> dict:
        p = Path(path)
        if not p.is_file():
            return {"status": "error_file_not_found", "path": str(path)}
        key = str(p.resolve())
        digest = sha256 or hash_file(p)
        self._records[key] = {
            "path": key,
            "name": p.name,
            "size": int(os.path.getsize(p)),
            "sha256": digest,
            "tags": sorted({str(t) for t in (tags or [])}),
        }
        return {"status": "ok", "path": key, "sha256": digest}

    def find_by_tag(self, tag) -> list:
        tag = str(tag)
        return sorted(
            (r for r in self._records.values() if tag in r["tags"]),
            key=lambda r: r["path"],
        )

    def find_duplicates(self) -> list:
        by_hash: dict = {}
        for r in self._records.values():
            by_hash.setdefault(r["sha256"], []).append(r)
        return sorted(
            (sorted(group, key=lambda r: r["path"]) for group in by_hash.values() if len(group) > 1),
            key=lambda g: g[0]["path"],
        )

    def stats(self) -> dict:
        total_size = sum(r["size"] for r in self._records.values())
        return {"files": len(self._records), "total_size": total_size}


__all__ = ["CHUNK", "FEATURE_ID", "FEATURE_NAME", "ArchiveIndex", "hash_file"]
