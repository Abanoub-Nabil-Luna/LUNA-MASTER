# -*- coding: utf-8 -*-
"""ناقل الأحداث — EventBus: أنماط مدقّقة (validated) + اشتراكات خيط-الآمنة.

الأحداث هي الجسر الوحيد المسموح بين خدمات الخلفية والواجهة الرسومية:
- الخدمة تنشر حدثًا هنا ولا تلمس Qt أبدًا.
- الواجهة تشترك وتحوّل التحديثات إلى signal عبر مُستدعى آمن تُمرَّره.

كل اسم حدث له مخطط في EVENT_SCHEMAS (الحقول الإلزامية). النشر بمخطط غير معروف
أو بحقول ناقصة يُرفض — لا أحداث صامتة المشوهة.
"""
from __future__ import annotations

import threading
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable

# --- مخططات الأحداث القياسية (اسم → الحقول الإلزامية) ------------------------
EVENT_SCHEMAS: dict = {
    # محادثة/رسائل
    'conversation.started': {'conversation_id'},
    'conversation.updated': {'conversation_id'},
    'message.delta': {'conversation_id', 'message_id', 'delta'},
    'message.completed': {'conversation_id', 'message_id'},
    # صوت
    'voice.started': {'session_id'},
    'voice.transcribed': {'session_id', 'text'},
    'voice.interrupted': {'session_id'},
    # شاشة/سياق
    'screen.context.updated': {'source'},
    # مهام
    'task.created': {'task_id'},
    'task.progress': {'task_id', 'progress'},
    'task.needs_approval': {'task_id', 'action'},
    'task.completed': {'task_id'},
    'task.failed': {'task_id', 'error'},
    'task.cancelled': {'task_id'},
    # ذاكرة
    'memory.created': {'memory_id'},
    'memory.updated': {'memory_id'},
    'memory.deleted': {'memory_id'},
    # صحة الوحدات
    'module.health_changed': {'module_id', 'health'},
}


class EventError(ValueError):
    pass


@dataclass(frozen=True)
class Event:
    """حدث موحّد — الاسم + الحمولة المدقّقة + طابع زمني UTC + معرّف المُصدر."""
    name: str
    payload: dict = field(default_factory=dict)
    source: str = ''
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    cancelled: bool = False


class EventBus:
    """ناقل بسيط وخيط-الآمن — اشتراك بالمطابقة أو بـ'*' لكل الأحداث."""

    def __init__(self):
        self._lock = threading.RLock()
        self._subscribers: dict = {}  # name -> list[callable(Event)]
        self._history: list = []      # تتبع محدود للأحداث الأخيرة (تشخيص)

    # --- النشر --------------------------------------------------------------
    def publish(self, name: str, payload: dict | None = None, source: str = '') -> Event:
        if name not in EVENT_SCHEMAS:
            raise EventError(f'unknown event name: {name!r} — add it to EVENT_SCHEMAS first')
        payload = dict(payload or {})
        missing = EVENT_SCHEMAS[name] - set(payload)
        if missing:
            raise EventError(f'{name}: missing required fields: {sorted(missing)}')
        event = Event(name=name, payload=payload, source=source)
        with self._lock:
            self._history.append(event)
            del self._history[:-200]  # احتفاظ محدود
            subscribers = [cb for pattern, cbs in self._subscribers.items()
                           if pattern == name or pattern == '*' for cb in cbs]
        # الاستدعاء خارج القفل — المشترك لا يحتجز الناشر
        for cb in subscribers:
            try:
                cb(event)
            except Exception:
                # عزل المشتركين: فشل أحدهم لا يمنع البقية ولا يسقط الناشر
                continue
        return event

    # --- الاشتراك ------------------------------------------------------------
    def subscribe(self, name: str, callback: Callable[[Event], None]) -> Callable[[], None]:
        """يرجع دالة إلغاء اشتراك — لا حاجة لحفظ مقابض داخلية."""
        if name != '*' and name not in EVENT_SCHEMAS:
            raise EventError(f'cannot subscribe to unknown event: {name!r}')
        with self._lock:
            self._subscribers.setdefault(name, []).append(callback)

        def unsubscribe() -> None:
            with self._lock:
                cbs = self._subscribers.get(name, [])
                if callback in cbs:
                    cbs.remove(callback)

        return unsubscribe

    def history(self) -> tuple:
        with self._lock:
            return tuple(self._history)

    def clear_history(self) -> None:
        with self._lock:
            self._history.clear()
