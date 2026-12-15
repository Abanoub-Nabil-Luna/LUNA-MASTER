"""Catalog feature: LOKY-047 (الأرشيف الذكي).

فهرس أرشيف محلي: توثيق الملفات (حجم، بصمة SHA-256، وسوم) وبحث بالوسم
وكشف التكرار بالبصمة — فهرسة فقط: لا نقل ولا حذف ولا لمس للملفات
(تنظيم التنزيلات الموجود يبقى هو المتحرك الوحيد).
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path

FEATURE_ID = "LOKY-047"
FEATURE_NAME = "الأرشيف الذكي"

CHUNK = 1 << 20
MAX_VERSION_HISTORY = 20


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
    """فهرس قراءة فقط للملفات — الحذف والنقل خارج نطاق هذه الوحدة عمدًا.

    إدارة الأرشيف هنا تعني: دفتر دائم (Ledger) قابل للحفظ، وسوم قابلة
    للإدارة (إعادة تسمية/حذف/إحصاء)، سجل إصدارات لكل ملف، وسياسة احتفاظ
    إبلاغية ترشّح المرشحين للمراجعة — بدون أي حذف فعلي (القرار للمستخدم).
    """

    def __init__(self, ledger_path=None):
        self._records: dict = {}
        self.ledger_path = Path(ledger_path) if ledger_path is not None else None

    def load(self) -> dict:
        if self.ledger_path is None:
            return {"status": "no_ledger_path"}
        if not self.ledger_path.is_file():
            return {"status": "empty", "records": 0}
        try:
            data = json.loads(self.ledger_path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            return {"status": "error_ledger_unreadable", "error": type(exc).__name__}
        records = data.get("records") if isinstance(data, dict) else None
        if not isinstance(records, dict):
            return {"status": "error_ledger_schema"}
        self._records = {str(k): v for k, v in records.items() if isinstance(v, dict)}
        return {"status": "ok", "records": len(self._records)}

    def save(self) -> dict:
        if self.ledger_path is None:
            return {"status": "no_ledger_path"}
        try:
            self.ledger_path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.ledger_path.with_suffix(".tmp")
            tmp.write_text(json.dumps({"records": self._records}, ensure_ascii=False), encoding="utf-8")
            os.replace(tmp, self.ledger_path)
        except OSError as exc:
            return {"status": "error_ledger_write", "error": type(exc).__name__}
        return {"status": "ok", "records": len(self._records)}

    def index_file(self, path, *, sha256=None, tags=None, note: str | None = None) -> dict:
        p = Path(path)
        if not p.is_file():
            return {"status": "error_file_not_found", "path": str(path)}
        key = str(p.resolve())
        digest = sha256 or hash_file(p)
        now = time.time()
        prev = self._records.get(key)
        history = list(prev.get("history", [])) if prev else []
        if prev and prev.get("sha256") and prev["sha256"] != digest:
            history.append({"sha256": prev["sha256"], "size": prev.get("size"), "superseded_at": now})
            history = history[-MAX_VERSION_HISTORY:]
        self._records[key] = {
            "path": key,
            "name": p.name,
            "size": int(os.path.getsize(p)),
            "sha256": digest,
            "tags": sorted({str(t) for t in (tags or (prev.get("tags", []) if prev else []))}),
            "indexed_at": now,
            "reindexed": bool(prev),
            "history": history,
            "note": str(note) if note else (prev.get("note") if prev else None),
        }
        return {"status": "ok", "path": key, "sha256": digest,
                "versions_count": len(history) + 1}

    def rename_tag(self, old, new) -> dict:
        old, new = str(old), str(new)
        if not old or not new:
            return {"status": "error_empty_tag"}
        touched = 0
        for rec in self._records.values():
            if old in rec["tags"]:
                rec["tags"] = sorted({new if t == old else t for t in rec["tags"]})
                touched += 1
        return {"status": "ok", "renamed_from": old, "renamed_to": new, "records": touched}

    def remove_tag(self, tag) -> dict:
        tag = str(tag)
        touched = 0
        for rec in self._records.values():
            if tag in rec["tags"]:
                rec["tags"] = [t for t in rec["tags"] if t != tag]
                touched += 1
        return {"status": "ok", "removed": tag, "records": touched}

    def list_tags(self) -> list:
        counts: dict = {}
        for rec in self._records.values():
            for tag in rec["tags"]:
                counts[tag] = counts.get(tag, 0) + 1
        return sorted(({"tag": t, "count": c} for t, c in counts.items()),
                      key=lambda e: (-e["count"], e["tag"]))

    def retention_candidates(self, *, older_than_days: float, tags=None) -> list:
        """ترشيح إبلاغي فقط — لا حذف هنا أبدًا."""
        if older_than_days <= 0:
            return []
        cutoff = time.time() - float(older_than_days) * 86400.0
        wanted = {str(t) for t in (tags or [])}
        out = []
        for rec in self._records.values():
            if rec.get("indexed_at", 0) >= cutoff:
                continue
            if wanted and not (wanted & set(rec["tags"])):
                continue
            out.append({"path": rec["path"], "name": rec["name"], "size": rec["size"],
                        "last_indexed": rec["indexed_at"], "tags": list(rec["tags"])})
        return sorted(out, key=lambda r: r["last_indexed"])

    RETENTION_DECISIONS = ("keep", "archive", "delete_approved", "dismiss")

    def record_retention_decision(self, path, decision, *, note: str | None = None) -> dict:
        """توثيق قرار مراجعة لمرشح احتفاظ — قرار لا تنفيذ.

        «delete_approved» تسجيل موافقة المستخدم فقط؛ الحذف الفعلي يبقى في مساره
        الخاص ببوابة الصلاحيات المركزية ولا يجري هنا إطلاقًا. كل قرار يُحفظ
        في سجل الملف نفسه بتاريخه، والقرارات القديمة تبقى ظاهرة بلا مسح.
        """
        decision = str(decision or "").strip()
        if decision not in self.RETENTION_DECISIONS:
            return {"status": "error_invalid_decision",
                    "allowed": list(self.RETENTION_DECISIONS)}
        key = str(Path(path).resolve())
        rec = self._records.get(key)
        if rec is None:
            return {"status": "error_not_indexed", "path": key}
        entry = {"decision": decision, "decided_at": time.time()}
        if note:
            entry["note"] = str(note)[:300]
        rec.setdefault("retention_decisions", []).append(entry)
        rec["retention_last"] = entry
        saved = self.save()
        return {"status": "ok", "path": key, "decision": decision,
                "persisted": saved.get("status") == "ok"}

    def pending_retention_candidates(self, *, older_than_days: float, tags=None) -> list:
        """المرشحون الذين لم يصدر بشأنهم قرار مراجعة بعد — للواجهة والمراجعة."""
        decided = {r["path"] for r in self._records.values() if r.get("retention_last")}
        return [c for c in self.retention_candidates(older_than_days=older_than_days, tags=tags)
                if c["path"] not in decided]

    def retention_history(self, path) -> list:
        key = str(Path(path).resolve())
        rec = self._records.get(key)
        return list(rec.get("retention_decisions", [])) if rec else []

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
