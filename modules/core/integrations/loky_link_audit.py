# -*- coding: utf-8 -*-
"""سجل تدقيق أحداث الرفيق في الخادم (نظام #21) — بلا شبكة.

يسجل أحداث ربط الجهاز لأغراض المالك (إقران، توقيع مرفوض، رفع مرفق،
فشل شبكة) في JSON Lines بحد دوران صريح، وأنواع مغلقة، وتنقية إلزامية
لأي تفصيل نصي (حماية من تسرب رموز/مفاتيح حتى لو قُرئ السجل كله).

الخصوصية والأمان:
- لا رموز إقران ولا توقيعات ولا base64 في السجل — التنقية الحتمية
  تستبدلها بعلامات، والقص عند 80 حرفًا.
- الأنواع مغلقة؛ أي نوع آخر رفض (لا نص حر من الشبكة).
- القراءة بأحدث أولًا وعدادات لكل نوع، ولا يخرج السجل من الجهاز.

الصدق: مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
التشغيل: python -m pytest tests/test_loky_link_audit.py -q
"""
from __future__ import annotations

import datetime
import json
import os
from pathlib import Path
import re
import threading

MAX_EVENTS = 500
MAX_DETAIL = 80

EVENT_TYPES = frozenset({
    "device_paired",
    "device_unpaired",
    "signature_rejected",
    "attachment_saved",
    "attachment_rejected",
    "voice_saved",
    "voice_rejected",
    "notifications_fetched",
    "study_sync_used",
    "pc_action_blocked",
})

_HEX_RE = re.compile(r"[0-9a-fA-F]{16,}")
_B64_RE = re.compile(r"[A-Za-z0-9+/=]{24,}")
_CODE_RE = re.compile(r"\b[ABCDEFGHJKLMNPQRSTUVWXYZ23456789]{6,}\b")


class CompanionAuditLog:
    """سجل تدقيق محلي داخل مجلد أساس واحد."""

    def __init__(self, base_dir, max_events: int = MAX_EVENTS) -> None:
        if not 10 <= int(max_events) <= 2000:
            raise ValueError("سعة السجل بين 10 و 2000.")
        self.base = Path(base_dir)
        self.file = self.base / "companion-audit.jsonl"
        self.max_events = int(max_events)
        self._lock = threading.Lock()
        self.base.mkdir(parents=True, exist_ok=True)

    def append(self, event_type: str, detail: str = "", device_id: str = "") -> dict:
        """إلحاق حدث: نوع معروف إلزاميًا وتفصيل منقّى حتميًا."""
        if event_type not in EVENT_TYPES:
            raise ValueError("نوع حدث غير معروف: " + str(event_type)[:20])
        row = {
            "type": event_type,
            "detail": _redact(detail),
            "device_id": str(device_id or "")[:64],
            "at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        }
        line = json.dumps(row, ensure_ascii=False, sort_keys=True)
        with self._lock:
            with open(self.file, "a", encoding="utf-8") as handle:
                handle.write(line + "\n")
            self._rotate_locked()
        return dict(row)

    def recent(self, limit: int = 50, event_type: str = "") -> list:
        """أحدث الأحداث (الأحدث أولًا) بحد 1..500 وفلتر نوع اختياري."""
        try:
            bounded = int(limit)
        except (TypeError, ValueError):
            bounded = 50
        bounded = max(1, min(bounded, 500))
        rows = self._read_rows()
        if event_type:
            if event_type not in EVENT_TYPES:
                raise ValueError("نوع حدث غير معروف: " + str(event_type)[:20])
            rows = [row for row in rows if row.get("type") == event_type]
        return [dict(row) for row in reversed(rows[-bounded:])]

    def count_by_type(self) -> dict:
        counts: dict = {}
        for row in self._read_rows():
            key = str(row.get("type", "?"))
            counts[key] = counts.get(key, 0) + 1
        return counts

    def size(self) -> int:
        return len(self._read_rows())

    # ---------- الداخلية ----------

    def _read_rows(self) -> list:
        if not self.file.exists():
            return []
        rows: list = []
        try:
            with open(self.file, "r", encoding="utf-8") as handle:
                for line in handle:
                    stripped = line.strip()
                    if not stripped:
                        continue
                    try:
                        row = json.loads(stripped)
                        if isinstance(row, dict) and row.get("type"):
                            rows.append(row)
                    except ValueError:
                        continue
        except OSError:
            return []
        return rows[-self.max_events:]

    def _rotate_locked(self) -> None:
        rows = self._read_rows()
        if len(rows) <= self.max_events:
            return
        lines = [json.dumps(row, ensure_ascii=False, sort_keys=True) for row in rows[-self.max_events:]]
        staging = self.file.with_name(self.file.name + ".part")
        with open(staging, "w", encoding="utf-8") as handle:
            for line in lines:
                handle.write(line + "\n")
        os.replace(staging, self.file)


def _redact(detail) -> str:
    """تنقية حتمية: مسافات، قص، ثم علامات لما يشبه بيانات حساسة."""
    text = " ".join(str(detail or "").split())[:MAX_DETAIL]
    text += "…" if len(text) == MAX_DETAIL else ""
    text = _HEX_RE.sub("[أُزيل]", text)
    text = _B64_RE.sub("[أُزيل]", text)
    text = _CODE_RE.sub("[رمز]", text)
    return text
