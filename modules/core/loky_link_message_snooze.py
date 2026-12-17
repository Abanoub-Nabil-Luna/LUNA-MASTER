# -*- coding: utf-8 -*-
"""تأجيل الرسائل محليًا: جدولة تذكير بقراءة رسالة لاحقًا
(15 دقيقة، ساعة، غدًا 9 صباحًا) مع قرارات مغقولة للوقت —
محلي 127.0.0.1 فقط، بلا شبكة ولا إشعارات فعلية. نظام #21.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, time, timedelta, timezone
from typing import Dict, List, Optional


PRESETS_MINUTES = {"soon": 15, "hour": 60}


@dataclass
class SnoozedItem:
    message_id: str
    conversation_id: str
    due_at: datetime


class MessageSnoozeBoard:
    """لوحة تأجيل الرسائل: جدولة واستعلام وقرار الحين."""

    def __init__(self, morning_hour: int = 9):
        if not (0 <= morning_hour <= 23):
            raise ValueError("ساعة الصباح بين 0 و23")
        self._morning = morning_hour
        self._items: Dict[str, SnoozedItem] = {}

    def snooze(self, message_id: str, conversation_id: str,
               preset: str, now: datetime) -> datetime:
        """تأجيل رسالة بحساب موعد الاستحقاق وإرجاعه."""
        if not message_id.strip() or not conversation_id.strip():
            raise ValueError("معرفات مطلوبة")
        if now.tzinfo is None:
            now = now.replace(tzinfo=timezone.utc)
        if preset in PRESETS_MINUTES:
            due = now + timedelta(minutes=PRESETS_MINUTES[preset])
        elif preset == "tomorrow":
            day = (now + timedelta(days=1)).date()
            due = datetime.combine(day, time(self._morning), tzinfo=now.tzinfo)
        else:
            raise ValueError("إعداد غير معروف: " + preset)
        self._items[message_id] = SnoozedItem(message_id, conversation_id, due)
        return due

    def is_snoozed(self, message_id: str) -> bool:
        return message_id in self._items

    def due_at(self, message_id: str) -> Optional[datetime]:
        it = self._items.get(message_id)
        return it.due_at if it else None

    def cancel(self, message_id: str) -> bool:
        """إلغاء تأجيل؛ True إن كان مؤجلًا."""
        if message_id in self._items:
            del self._items[message_id]
            return True
        return False

    def due_now(self, now: datetime) -> List[SnoozedItem]:
        """المؤجلات التي حل موعدها مرتبة بالأسبق."""
        if now.tzinfo is None:
            now = now.replace(tzinfo=timezone.utc)
        out = [it for it in self._items.values() if it.due_at <= now]
        return sorted(out, key=lambda it: it.due_at)

    def pop_due(self, now: datetime) -> List[SnoozedItem]:
        """سحب المستحقات من اللوحة (لعرضها مرة واحدة)."""
        due = self.due_now(now)
        for it in due:
            del self._items[it.message_id]
        return due

    def count(self) -> int:
        return len(self._items)

    def morning_hour(self) -> int:
        return self._morning
