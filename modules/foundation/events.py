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
import json
import math
import threading
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Callable

from .secrets import scrub_text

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
    # دورة حياة مهام الوكلاء (منسق المهام — بنود 52–65): أذونات لكل مهمة،
    # تحقق المخرجات قبل الإعلان، الاستعادة بعد الانهيار، ومصالحة الأثر غير المحسوم.
    'task.permission': {'task_id', 'request_id', 'step_id', 'decision'},
    'task.verification': {'task_id', 'passed', 'reason'},
    'task.recovered': {'task_id', 'state', 'dead_letter'},
    'task.needs_reconciliation': {'task_id', 'step_id', 'key'},
    'task.effect_resolved': {'key', 'decision'},
    'task.subtask': {'task_id', 'parent_id', 'agent_role'},
    'subagent.state': {'task_id', 'state'},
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

# حقول اختيارية موثقة لكل حدث: مسموح ذكرها أو إسقاطها، وكل ما عداها (مع
# EVENT_SCHEMAS) يظل مرفوضًا في الوضع الصارم.
_EVENT_OPTIONAL_FIELDS: dict = {
    'task.failed': {'details'},
    # حقول إثرائية لحدث إنشاء المهمة (منسق المهام): الهدف والأولوية وربط
    # سجل الحياة وعدد الخطوات وعلامة الاستعادة بعد الانهيار.
    'task.created': {'goal', 'priority', 'journal_id', 'steps', 'recovered'},
    # حالة الوكيل الفرعي: الخطأ اختياري (يُذكر عند الفشل فقط) ودور الوكيل
    # اختياري (يُذكر في مهام موزعة على أدوار وكلاء).
    'subagent.state': {'error', 'agent_role'},
    # حقول إثرائية لنتيجة الإنهاء والإلغاء من منسق المهام.
    'task.completed': {'verified'},
    'task.cancelled': {'reason'},
}

# سياسة صارمة: أي حقل غير معروف في الحمولة يُرفض — الأحداث وثائق لا حقيبة قمامة.
_STRICT_UNKNOWN_FIELDS = True
_MAX_SUBSCRIBER_ERRORS = 200
_MAX_SUBSCRIBER_ERROR_CHARS = 1_000
_MAX_EVENT_PAYLOAD_BYTES = 128 * 1024
_MAX_EVENT_SOURCE_CHARS = 120


def _safe_subscriber_error(value: object) -> str:
    try:
        return scrub_text(str(value), max_chars=_MAX_SUBSCRIBER_ERROR_CHARS)
    except Exception:
        return "[REDACTION_UNAVAILABLE]"


def _redacted_exception(exc: Exception) -> Exception:
    """نسخة من الاستثناء رسالتها منظفة من الأسرار — نفس النوع إن أمكن."""
    try:
        safe_message = scrub_text(str(exc), max_chars=_MAX_SUBSCRIBER_ERROR_CHARS)
        return type(exc)(safe_message)
    except Exception:
        try:
            return RuntimeError(_safe_subscriber_error(exc))
        except Exception:
            return RuntimeError("[REDACTION_UNAVAILABLE]")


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
        required = EVENT_SCHEMAS[name] - _EVENT_OPTIONAL_FIELDS.get(name, set())
        missing = required - set(payload)
        if missing:
            raise EventError(f'{name}: missing required fields: {sorted(missing)}')
        allowed = EVENT_SCHEMAS[name] | _EVENT_OPTIONAL_FIELDS.get(name, set())
        unknown = set(payload) - allowed
        if _STRICT_UNKNOWN_FIELDS and unknown:
            raise EventError(f'{name}: unknown fields rejected: {sorted(unknown)}')
        # قواعد الأنواع لكل حدث: {اسم الحدث: {اسم الحقل: الأنواع المقبولة}}
        type_rules = _FIELD_TYPE_RULES.get(name)
        if type_rules:
            for field_name, expected in type_rules.items():
                value = payload.get(field_name)
                if field_name in payload and (
                    isinstance(value, bool) or not isinstance(value, expected)
                ):
                    got = type(value).__name__
                    raise EventError(
                        f'{name}: field {field_name!r} must be a number, got {got}')
        if name == "task.progress":
            try:
                progress = float(payload["progress"])
            except (TypeError, ValueError, OverflowError) as exc:
                raise EventError("task.progress: progress must be finite and within [0, 1]") from exc
            if not math.isfinite(progress) or not 0.0 <= progress <= 1.0:
                raise EventError("task.progress: progress must be finite and within [0, 1]")

    # --- النشر --------------------------------------------------------------
    def publish(self, name: str, payload: dict | None = None, source: str = '') -> Event:
        if not isinstance(name, str) or name not in EVENT_SCHEMAS:
            raise EventError(f'unknown event name: {name!r} — add it to EVENT_SCHEMAS first')
        if payload is None:
            payload = {}
        if not isinstance(payload, dict):
            raise EventError("event payload must be a dict")
        if not isinstance(source, str):
            raise EventError("event source must be a string")
        try:
            payload_copy = copy.deepcopy(payload)
            encoded_payload = json.dumps(
                payload_copy,
                ensure_ascii=False,
                separators=(",", ":"),
                default=str,
            )
            if len(encoded_payload.encode("utf-8")) > _MAX_EVENT_PAYLOAD_BYTES:
                raise EventError("event payload exceeds the size limit")
            # Scrub structured JSON so sensitive field names (api_key/token/password)
            # are masked as well as bare credential strings before subscribers/history.
            safe_payload_text = scrub_text(encoded_payload)
            payload_copy = json.loads(safe_payload_text)
            safe_source = scrub_text(source, max_chars=_MAX_EVENT_SOURCE_CHARS)
        except EventError:
            raise
        except Exception as exc:
            raise EventError("event payload could not be copied or sanitized safely") from exc
        self._validate_payload(name, payload_copy)
        event = Event(name=name, payload=payload_copy, source=safe_source)
        with self._lock:
            self._history.append(Event(
                name=event.name,
                payload=copy.deepcopy(event.payload),
                source=event.source,
                timestamp=event.timestamp,
                cancelled=event.cancelled,
            ))
            del self._history[:-200]
            subscribers = [
                callback
                for pattern, callbacks in self._subscribers.items()
                if pattern == name or pattern == "*"
                for callback in callbacks
            ]

        # Each subscriber gets its own payload copy. A buggy/hostile subscriber
        # cannot modify data seen by other subscribers or the publisher.
        for callback in subscribers:
            delivered = Event(
                name=event.name,
                payload=copy.deepcopy(event.payload),
                source=event.source,
                timestamp=event.timestamp,
                cancelled=event.cancelled,
            )
            try:
                callback(delivered)
            except Exception as exc:
                callback_name = _safe_subscriber_error(
                    getattr(callback, "__name__", type(callback).__name__)
                )
                safe_error = _safe_subscriber_error(exc)
                with self._lock:
                    self.subscriber_errors.append((event.name, callback_name, safe_error))
                    del self.subscriber_errors[:-_MAX_SUBSCRIBER_ERRORS]
                if self._on_subscriber_error is not None:
                    try:
                        # نسخة معزولة: تعديل المشترك لا يُلوّث ما يراه خطاف الخطأ،
                        # ورسالة الاستثناء تُنظَّف من الأسرار قبل التسليم.
                        isolated = Event(
                            name=event.name,
                            payload=copy.deepcopy(event.payload),
                            source=event.source,
                            timestamp=event.timestamp,
                            cancelled=event.cancelled,
                        )
                        self._on_subscriber_error(
                            event.name, isolated, _redacted_exception(exc))
                    except Exception:
                        pass
        return Event(
            name=event.name,
            payload=copy.deepcopy(event.payload),
            source=event.source,
            timestamp=event.timestamp,
            cancelled=event.cancelled,
        )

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
            return tuple(copy.deepcopy(self._history))

    def clear_history(self) -> None:
        with self._lock:
            self._history.clear()
