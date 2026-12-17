# -*- coding: utf-8 -*-
"""محفوظات شات الرفيق في الخادم (نظام #21) — بلا شبكة.

مسار /v1/history الحالي يخدم محفوظات واجهة سطح المكتب. هذا المخزن مخصص
لجلسة الرفيق منفصلة: رسائل صادرة/واردة بين الجهاز وLUNA تُخزن محليًا
بسقف صريح، ليعود التطبيق ويعرض آخر محادثة بعد الإغلاق.

القواعد:
- النص ≤ 4000 حرف (مطابق MAX_TEXT) والاتجاه قيمة مغلقة.
- سجل JSON Lines بحد 500 رسالة مع دوران ذري.
- السقوف والحدود في القراءة (1..200) مطابقة لسلوك MAX_HISTORY.
- الخصوصية: بيانات المالك على جهاز المالك فقط — لا تصدير ولا شبكة.

الصدق: مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
التشغيل: python -m pytest tests/test_loky_link_chat_history.py -q
"""
from __future__ import annotations

import datetime
import json
import os
import threading
from pathlib import Path

MAX_TEXT = 4000
MAX_MESSAGES = 500
MAX_LIST_LIMIT = 200
DIRECTIONS = frozenset({"outgoing", "incoming"})


class ChatHistoryError(Exception):
    """رفض عملية محفوظات بأسباب عربية واضحة."""


class CompanionChatHistory:
    """محفوظات جلسة الرفيق داخل مجلد أساس واحد."""

    def __init__(self, base_dir, max_messages: int = MAX_MESSAGES) -> None:
        if not 50 <= int(max_messages) <= 2000:
            raise ValueError("سعة المحفوظات بين 50 و 2000.")
        self.base = Path(base_dir)
        self.file = self.base / "companion-chat.jsonl"
        self.max_messages = int(max_messages)
        self._lock = threading.Lock()
        self.base.mkdir(parents=True, exist_ok=True)

    def append(self, direction: str, text: str, device_id: str = "", attachment_count: int = 0) -> dict:
        """إلحاق رسالة: اتجاه مفتوح فقط ونص مطابق لحد MAX_TEXT."""
        if direction not in DIRECTIONS:
            raise ChatHistoryError("اتجاه رسالة غير معروف.")
        clean = " ".join(str(text or "").split())
        if not clean:
            raise ChatHistoryError("نص الرسالة مطلوب.")
        if len(clean) > MAX_TEXT:
            raise ChatHistoryError("نص الرسالة أطول من 4000 حرف.")
        if not 0 <= int(attachment_count) <= 4:
            raise ChatHistoryError("عدد المرفقات بين 0 و 4.")
        row = {
            "direction": direction,
            "text": clean,
            "attachments": int(attachment_count),
            "device_id": str(device_id or "")[:64],
            "at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        }
        line = json.dumps(row, ensure_ascii=False, sort_keys=True)
        with self._lock:
            with open(self.file, "a", encoding="utf-8") as handle:
                handle.write(line + "\n")
            self._rotate_locked()
        return dict(row)

    def recent(self, limit: int = 50, direction: str = "") -> list:
        """أحدث الرسائل (الأحدث أولًا) بحد 1..200 وفلتر اتجاه اختياري."""
        try:
            bounded = int(limit)
        except (TypeError, ValueError):
            bounded = 50
        bounded = max(1, min(bounded, MAX_LIST_LIMIT))
        rows = self._read_rows()
        if direction:
            if direction not in DIRECTIONS:
                raise ChatHistoryError("اتجاه رسالة غير معروف.")
            rows = [row for row in rows if row.get("direction") == direction]
        return [dict(row) for row in reversed(rows[-bounded:])]

    def count(self) -> int:
        return len(self._read_rows())

    def clear(self) -> int:
        """مسح المحفوظات (بأمر المالك) — يعيد عدد ما حُذف."""
        rows = self._read_rows()
        with self._lock:
            if self.file.exists():
                os.remove(self.file)
        return len(rows)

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
                        if isinstance(row, dict) and row.get("direction") in DIRECTIONS:
                            rows.append(row)
                    except ValueError:
                        continue
        except OSError:
            return []
        return rows[-self.max_messages:]

    def _rotate_locked(self) -> None:
        rows = self._read_rows()
        if len(rows) <= self.max_messages:
            return
        lines = [json.dumps(row, ensure_ascii=False, sort_keys=True) for row in rows[-self.max_messages:]]
        staging = self.file.with_name(self.file.name + ".part")
        with open(staging, "w", encoding="utf-8") as handle:
            for line in lines:
                handle.write(line + "\n")
        os.replace(staging, self.file)
