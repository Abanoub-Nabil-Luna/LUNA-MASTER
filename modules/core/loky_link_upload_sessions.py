# -*- coding: utf-8 -*-
"""سجل جلسات رفع محلي — النظام #21 (محلي فقط).

جلسة رفع لكل ملف: بداية، نهاية، بايتات، نتيجة، مع حد
أقصى للسجل وإحصاءات نجاح/فشل. بلا شبكة ولا قرص.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

RESULTS = ("ok", "failed", "cancelled")
MAX_SESSIONS = 300


class UploadSessionLogError(ValueError):
    """خطأ تحقق في سجل جلسات الرفع."""


class UploadSessionLog:
    """سجل جلسات رفع بسعة محصورة."""

    def __init__(self, capacity: int = MAX_SESSIONS):
        if not isinstance(capacity, int) or not 10 <= capacity <= 1000:
            raise UploadSessionLogError("السعة 10..1000")
        self.capacity = capacity
        self._rows: List[Dict[str, Any]] = []

    def open(self, session_id: str, att_name: str, total_bytes: int, ts: int) -> Dict[str, Any]:
        """فتح جلسة؛ معرف مكرر أو بيانات سيئة ترفض."""
        if not session_id or any(r["id"] == session_id for r in self._rows):
            raise UploadSessionLogError("معرّف جلسة فارغ أو مكرر")
        if not att_name or not isinstance(total_bytes, int) or total_bytes <= 0:
            raise UploadSessionLogError("بيانات جلسة غير صالحة")
        row = {
            "id": session_id, "name": att_name[:120],
            "total_bytes": total_bytes, "sent_bytes": 0,
            "result": "", "started_ts": int(ts), "ended_ts": None,
        }
        self._rows.append(row)
        if len(self._rows) > self.capacity:
            self._rows.pop(0)
        return dict(row)

    def close(self, session_id: str, result: str, sent_bytes: int,
              ended_ts: int) -> bool:
        """إغلاق جلسة بنتيجة معروفة وبايتات ضمن الإجمالي."""
        if result not in RESULTS:
            raise UploadSessionLogError("نتيجة غير معروفة: " + str(result))
        row = next((r for r in self._rows if r["id"] == session_id), None)
        if row is None or row["result"]:
            return False
        if not isinstance(sent_bytes, int) or not 0 <= sent_bytes <= row["total_bytes"]:
            raise UploadSessionLogError("بايتات مرسلة خارج النطاق")
        row["result"] = result
        row["sent_bytes"] = sent_bytes
        row["ended_ts"] = int(ended_ts)
        return True

    def stats(self) -> Dict[str, int]:
        """إحصاءات: عدد الجلسات ونجاحها وفشلها."""
        ok = sum(1 for r in self._rows if r["result"] == "ok")
        failed = sum(1 for r in self._rows if r["result"] == "failed")
        cancelled = sum(1 for r in self._rows if r["result"] == "cancelled")
        open_count = sum(1 for r in self._rows if not r["result"])
        return {"total": len(self._rows), "ok": ok, "failed": failed,
                "cancelled": cancelled, "open": open_count}

    def recent(self, limit: int = 10) -> List[Dict[str, Any]]:
        """أحدث الجلسات المكتملة فقط."""
        if limit <= 0:
            return []
        done = [dict(r) for r in reversed(self._rows) if r["result"]]
        return done[:limit]

    def find(self, session_id: str) -> Optional[Dict[str, Any]]:
        """بحث بمعرّف."""
        row = next((r for r in self._rows if r["id"] == session_id), None)
        return dict(row) if row else None
