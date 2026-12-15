# -*- coding: utf-8 -*-
"""ناقل الأحداث — EventBus: أنماط مدقّقة (validated) + اشتراكات خيط-الآمنة.

الأحداث هي الجسر الوحيد المسموح بين خدمات الخلفية والواجهة الرسومية:
- الخدمة تنشر حدثًا هنا ولا تلمس Qt أبدًا.
- الواجهة تشترك وتحوّل التحديثات إلى signal عبر مُستدعى آمن تُمرَّره.

كل اسم حدث له مخطط في EVENT_SCHEMAS (الحقول الإلزامية). النشر بمخطط غير معروف
أو بحقول ناقصة يُرفض — لا أحداث صامتة المشوهة.
"""
from __future__ import annotations

import copy
import math
import threading
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Callable

# --- مخططات الأحداث القياسية (اسم → الحقول الإلزامية) ------------------------
EVENT_SCHEMAS: dict = {
    # محادثة/رسائل
    'conversation.started': {'conversation_id'},
    'conversation.updated': {'conversation_id'},
    'message.delta': {'conversation_id', 'message_id', 'delta'},
    'message.completed': {'conversation_id', 'message_id'},
    'message.failed': {'conversation_id', 'message_id', 'error'},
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
    # الاستباقية والتكاملات (Proactive Core — الدفعة 1)
    'integration.event_received': {'source', 'kind', 'event_key'},
    'proactive.decision': {'event_key', 'decision'},
    'proactive.brief_ready': {'brief_id'},
    'approval.requested': {'request_id', 'action'},
    'approval.resolved': {'request_id', 'decision'},
    'durable.task_updated': {'task_id', 'state'},
    'durable.task_failed': {'task_id', 'step_id', 'goal', 'error', 'dead_letter'},
    'durable.recovered': {'resumed', 'skipped', 'unreadable'},
}

# قواعد أنواع الحقول — القيم خارج النوع تُرفض (fail-closed على التحقق).
_FIELD_TYPE_RULES: dict = {
    'task.progress': {'progress': (int, float)},
}

# سياسة صارمة: أي حقل غير معروف في الحمولة يُرفض — الأحداث وثائق لا حقيبة قمامة.
_STRICT_UNKNOWN_FIELDS = True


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

    def __init__(self, on_subscriber_error: Callable[[str, Event, Exception], None] | None = None):
        self._lock = threading.RLock()
        self._subscribers: dict = {}  # name -> list[callable(Event)]
        self._history: list = []      # تتبع محدود للأحداث الأخيرة (تشخيص)
        self._on_subscriber_error = on_subscriber_error
        self.subscriber_errors: list = []  # سجل مراقب: (event_name, callback_name, error)

    @staticmethod
    def _validate_payload(name: str, payload: dict) -> None:
        """تحقق كامل: الحقول الإلزامية + أنواعها + رفض الحقول غير المعروفة."""
        required = EVENT_SCHEMAS[name]
        missing = required - set(payload)
        if missing:
            raise EventError(f'{name}: missing required fields: {sorted(missing)}')
        unknown = set(payload) - required
        if _STRICT_UNKNOWN_FIELDS and unknown:
            raise EventError(f'{name}: unknown fields rejected: {sorted(unknown)}')
        # قواعد الأنواع لكل حدث: {اسم الحدث: {اسم الحقل: الأنواع المقبولة}}
        type_rules = _FIELD_TYPE_RULES.get(name)
        if type_rules:
            for field_name, expected in type_rules.items():
                if field_name in payload and not isinstance(payload[field_name], expected):
                    got = type(payload[field_name]).__name__
                    raise EventError(
                        f'{name}: field {field_name!r} must be a number, got {got}')

    # --- النشر --------------------------------------------------------------
    def publish(self, name: str, payload: dict | None = None, source: str = '') -> Event:
        if name not in EVENT_SCHEMAS:
            raise EventError(f'unknown event name: {name!r} — add it to EVENT_SCHEMAS first')
        payload = dict(payload or {})
        self._validate_payload(name, payload)
        event = Event(name=name, payload=payload, source=source)
        with self._lock:
            # نسخة معزولة في التاريخ — تعديل مشترك للحمولة لا يفسد التتبع.
            self._history.append(Event(name=event.name, payload=copy.deepcopy(event.payload),
                                       source=event.source, timestamp=event.timestamp,
                                       cancelled=event.cancelled))
            del self._history[:-200]  # احتفاظ محدود
            subscribers = [cb for pattern, cbs in self._subscribers.items()
                           if pattern == name or pattern == '*' for cb in cbs]
        # الاستدعاء خارج القفل — المشترك لا يحتجز الناشر
        for cb in subscribers:
            try:
                cb(event)
            except Exception as exc:
                # عزل المشتركين: فشل أحدهم لا يمنع البقية ولا يسقط الناشر — لكنه مراقَب.
                with self._lock:
                    self.subscriber_errors.append(
                        (event.name, getattr(cb, '__name__', repr(cb)), repr(exc)))
                if self._on_subscriber_error is not None:
                    try:
                        self._on_subscriber_error(event.name, event, exc)
                    except Exception:
                        pass
        return event

    # --- الاشتراك ------------------------------------------------------------
    def subscribe(self, name: str, callback: Callable[[Event], None]) -> Callable[[], None]:
        """يرجع دالة إلغاء اشتراك — لا حاجة لحفظ مقابض داخلية."""
        if name != '*' and name not in EVENT_SCHEMAS:
            raise EventError(f'cannot subscribe to unknown event: {name!r}')
        if not callable(callback):
            raise EventError("event subscriber must be callable")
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
