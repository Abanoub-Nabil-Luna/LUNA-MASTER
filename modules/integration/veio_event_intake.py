# -*- coding: utf-8 -*-
"""بوابة استقبال الأحداث الخارجية — Event Intake: تطبيع + إزالة تكرار + نشر آمن.

الطبقة الأولى في منظومة الاستباقية (Proactive Core): أي حدث قادم من مصدر خارجي
(Gmail/Drive/Slack/ملفات محلية/أي موصل) يدخل من هنا فقط:
- تطبيع إلى صيغة داخلية موحدة (normalized dict) بحقول محددة.
- مفتاح تكرار (event_key) مشتق حتميًا: نفس الحدث لا يُعالج مرتين — fail-closed.
- تنظيف الأسرار من الحمولة قبل أي تخزين أو نشر (foundation.secrets).
- النشر عبر EventBus المركزي فقط — لا استدعاءات مباشرة لأي نظام تنفيذ.

هذه الوحدة لا تقرر ولا تنفذ: القرار للقاضي الاستباقي (veio_proactive_v2)
والتنفيذ لمشغّل المهام الدائم (veio_durable_runner) عبر موافقات صريحة.
"""
from __future__ import annotations

import hashlib
import json
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from modules.foundation.events import EventBus
from modules.foundation.secrets import scrub_text

MAX_PAYLOAD_CHARS = 8000
MAX_SEEN_KEYS = 5000


class IntakeError(ValueError):
    pass


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _stable_hash(value: str) -> str:
    return hashlib.sha256(value.encode('utf-8', 'replace')).hexdigest()[:16]


def normalize_external_event(*, source: str, kind: str, payload: Any,
                             external_id: str = '',
                             occurred_at: str | None = None) -> dict:
    """يطبّع حدثًا خارجيًا إلى الصيغة الموحدة — بلا قرارات وبلا شبكة.

    - source/kind: معرفات نصية قصيرة (مثل 'gmail'/'message.received').
    - external_id: معرف المصدر الأصلي للح dedupe الحتمي؛ غيابه يشتق بصمة من الحمولة.
    - الحمولة تُنظَّف من الأسرار وتُقصّ إلى حد أقصى موثق.
    """
    src = str(source or '').strip().lower()[:40]
    knd = str(kind or '').strip().lower()[:80]
    if not src or not knd:
        raise IntakeError('source and kind are required')
    if not all(c.isalnum() or c in '._-' for c in src + knd):
        raise IntakeError('source/kind accept [a-z0-9._-] only')

    if isinstance(payload, (dict, list)):
        try:
            raw_text = json.dumps(payload, ensure_ascii=False, default=str)
        except (TypeError, ValueError):
            raw_text = str(payload)
    else:
        raw_text = str(payload or '')
    clean = scrub_text(raw_text, max_chars=MAX_PAYLOAD_CHARS)

    ext = str(external_id or '').strip()[:200]
    fingerprint = ext or _stable_hash(clean)
    event_key = f'{src}:{knd}:{fingerprint}'
    return {
        'event_key': event_key,
        'source': src,
        'kind': knd,
        'external_id': ext,
        'payload_text': clean,
        'occurred_at': str(occurred_at or _now_iso())[:80],
        'received_at': _now_iso(),
    }


class EventIntake:
    """خزان استقبال ذكي: يرفض المكرر، يخزّن المقبول، وينشر على الناقل المركزي."""

    def __init__(self, bus: EventBus, store_path: str | Path | None = None,
                 max_seen_keys: int = MAX_SEEN_KEYS):
        if bus is None:
            raise IntakeError('EventBus is required — intake publishes nowhere else')
        self._bus = bus
        self._lock = threading.RLock()
        self._max_seen = max(100, int(max_seen_keys))
        self.store_path = Path(store_path).expanduser() if store_path else None
        self._seen: dict[str, str] = self._load_seen()
        self.accepted: list[dict] = []
        self.rejected_duplicates = 0

    def _load_seen(self) -> dict:
        if self.store_path is None:
            return {}
        try:
            if not self.store_path.is_file():
                return {}
            data = json.loads(self.store_path.read_text(encoding='utf-8'))
            if isinstance(data, dict):
                return {str(k)[:300]: str(v)[:80] for k, v in list(data.items())[-self._max_seen:]}
        except (OSError, ValueError, TypeError):
            return {}
        return {}

    def _persist_seen(self) -> None:
        if self.store_path is None:
            return
        try:
            self.store_path.parent.mkdir(parents=True, exist_ok=True)
            self.store_path.write_text(
                json.dumps(self._seen, ensure_ascii=False), encoding='utf-8')
        except OSError:
            pass  # التخزين المؤجل أفضل من فقد حدث — الرصد عبر rejected_duplicates

    def submit(self, *, source: str, kind: str, payload: Any,
               external_id: str = '', occurred_at: str | None = None) -> dict | None:
        """يستقبل حدثًا: يرجع الحدث المطبَّع إن قُبل، أو None إن كان مكررًا.

        لا يرفع استثناء على التكرار — التكرار حالة متوقعة لا خطأ.
        """
        event = normalize_external_event(
            source=source, kind=kind, payload=payload,
            external_id=external_id, occurred_at=occurred_at)
        with self._lock:
            if event['event_key'] in self._seen:
                self.rejected_duplicates += 1
                return None
            self._seen[event['event_key']] = event['received_at']
            if len(self._seen) > self._max_seen:
                # إسقاط الأقدم إدراجًا — dict محافظ على ترتيب الإدراج
                for key in list(self._seen)[:len(self._seen) - self._max_seen]:
                    del self._seen[key]
            self.accepted.append(event)
            del self.accepted[:-200]
            self._persist_seen()
        self._bus.publish('integration.event_received',
                          {'source': event['source'], 'kind': event['kind'],
                           'event_key': event['event_key']},
                          source='event_intake')
        return event

    def seen_count(self) -> int:
        with self._lock:
            return len(self._seen)

    def is_duplicate(self, event_key: str) -> bool:
        with self._lock:
            return str(event_key) in self._seen
