# -*- coding: utf-8 -*-
"""سجل إشعارات الرفيق المحلي (نظام #21) — بلا شبكة: المصدر الافتراضي لمسار
GET /v1/notifications عندما لا يمرر التطبيق معالجه الخاص.

- التخزين JSON Lines (إلحاق ذري تحت قفل خيط) بأسلوب مخزن المرفقات.
- القراءة تقتصر على أحدث MAX_NOTIFICATIONS وتعيد الأحدث أولًا.
- الحقول: id / title / body / source / created_at / read.
- كل رفض برسالة عربية؛ لا مدخل مستخدم يدخل أي مسار (أسماء مولدة داخليًا).

الصدق: مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
التشغيل: python -m pytest tests/test_loky_companion_notifications.py -q
"""
from __future__ import annotations

import datetime
import json
import os
import re
import threading
import uuid
from pathlib import Path

MAX_NOTIFICATIONS = 500
MAX_TITLE = 120
MAX_BODY = 300
MAX_SOURCE = 60
MAX_LIST_LIMIT = 100
_ID_RE = re.compile(r"[0-9a-f]{32}")


class NotificationStoreError(Exception):
    """رفض عملية إشعارات بأسباب عربية واضحة."""


class CompanionNotificationStore:
    """سجل إشعارات محلي للرفيق داخل مجلد أساس واحد."""

    def __init__(self, base_dir) -> None:
        self.base = Path(base_dir)
        self.file = self.base / "notifications.jsonl"
        self._lock = threading.Lock()
        self.base.mkdir(parents=True, exist_ok=True)

    # ---------- أدوات داخلية ----------

    @staticmethod
    def _clean(text, limit: int) -> str:
        return " ".join(str(text or "").split())[:limit]

    @staticmethod
    def _now_iso() -> str:
        return datetime.datetime.now(datetime.timezone.utc).isoformat()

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
                        if isinstance(row, dict) and row.get("id"):
                            rows.append(row)
                    except ValueError:
                        continue  # سطر تالف يُتخطى ولا يُسقط السجل
        except OSError:
            return []
        return rows[-MAX_NOTIFICATIONS:]

    def _append_row(self, row: dict) -> None:
        line = json.dumps(row, ensure_ascii=False, sort_keys=True)
        with self._lock:
            with open(self.file, "a", encoding="utf-8") as handle:
                handle.write(line + "\n")

    def _rewrite(self, rows: list) -> None:
        lines = [json.dumps(row, ensure_ascii=False, sort_keys=True) for row in rows]
        staging = self.file.with_name(self.file.name + ".part")
        with self._lock:
            with open(staging, "w", encoding="utf-8") as handle:
                for line in lines:
                    handle.write(line + "\n")
            os.replace(staging, self.file)

    # ---------- الكتابة ----------

    def add(self, title, body="", source="") -> dict:
        """إضافة إشعار جديد: عنوان مطلوب والحقول تُنظف وتُقص."""
        clean_title = self._clean(title, MAX_TITLE)
        if not clean_title:
            raise NotificationStoreError("عنوان الإشعار مطلوب.")
        row = {
            "id": uuid.uuid4().hex,
            "title": clean_title,
            "body": self._clean(body, MAX_BODY),
            "source": self._clean(source, MAX_SOURCE),
            "created_at": self._now_iso(),
            "read": False,
        }
        self._append_row(row)
        return dict(row)

    def mark_read(self, notification_id, read=True) -> dict:
        """تعليم إشعار مقروءًا/غير مقروء بإعادة كتابة ذرية مضغوطة."""
        wanted = str(notification_id or "").strip()
        if not _ID_RE.fullmatch(wanted):
            raise NotificationStoreError("معرّف إشعار غير صالح.")
        rows = self._read_rows()
        target = None
        for row in rows:
            if row.get("id") == wanted:
                target = row
                break
        if target is None:
            raise NotificationStoreError("لا يوجد إشعار بهذا المعرف.")
        target["read"] = bool(read)
        self._rewrite(rows)
        return dict(target)

    # ---------- القراءة ----------

    def recent(self, limit=50) -> list:
        """أحدث الإشعارات (الأحدث أولًا) بحد 1..100 وافتراضي 50."""
        try:
            bounded = int(limit)
        except (TypeError, ValueError):
            bounded = 50
        bounded = max(1, min(bounded, MAX_LIST_LIMIT))
        rows = self._read_rows()
        return [dict(row) for row in reversed(rows[-bounded:])]

    def unread_count(self) -> int:
        return sum(1 for row in self._read_rows() if not row.get("read"))
