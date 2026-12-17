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
import os
import tempfile
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from modules.foundation.events import EventBus
from modules.foundation.secrets import scrub_text
from modules.foundation.path_safety import has_reparse_component, path_lock

MAX_PAYLOAD_CHARS = 8000
MAX_SEEN_KEYS = 5000
MAX_SEEN_STORE_BYTES = 2 * 1024 * 1024


class IntakeError(ValueError):
    pass


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _stable_hash(value: str) -> str:
    return hashlib.sha256(value.encode('utf-8', 'replace')).hexdigest()[:16]


PUBLISHED_AT_KEYS = (
    'published_at', 'published', 'date_published', 'published_time',
    'datepublished', 'pubdate', 'article:published_time', 'og:published_time',
)
PUBLISHED_AT_MAX_CHARS = 80


def _validate_iso8601(value: Any) -> str | None:
    """ISO-8601 with an explicit timezone only; returns the normalized
    string or None (نظام #7: تاريخ النشر حقل مستقل عن تاريخ الحدث)."""
    text_value = str(value).strip()
    if not text_value or len(text_value) > PUBLISHED_AT_MAX_CHARS:
        return None
    candidate = text_value[:-1] + '+00:00' if text_value.endswith(('Z', 'z')) else text_value
    try:
        parsed = datetime.fromisoformat(candidate)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return None
    return parsed.isoformat()


def extract_published_at(payload: Any) -> str | None:
    """يستخرج تاريخ النشر من حمولة حدث بحثي — فصلًا صريحًا عن تاريخ الحدث.

    بحث صارم في مفاتيح معروفة فقط داخل dict (بلا تخمين من نص حر — نفس مبدأ
    lok_web._iso_published)، والقيمة يجب أن تكون ISO-8601 بتوقيت صريح؛
    أي شيء آخر يُتجاهل بهدوء. التاريخ الناتج حقل مستقل: لا يدخل مفتاح
    التكرار ولا يُستخدم في occurred_at.
    """
    if not isinstance(payload, dict):
        return None
    lowered: dict[str, Any] = {}
    for key, value in payload.items():
        if isinstance(key, str):
            lowered[key.strip().lower()] = value
    for key in PUBLISHED_AT_KEYS:
        if key in lowered and lowered[key] is not None:
            validated = _validate_iso8601(lowered[key])
            if validated is not None:
                return validated
    meta = payload.get('meta')
    if isinstance(meta, dict):
        return extract_published_at(meta)
    return None


def normalize_external_event(*, source: str, kind: str, payload: Any,
                             external_id: str = '',
                             occurred_at: str | None = None,
                             published_at: str | None = None) -> dict:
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
    # published_at stays a separate stored field: it never joins the
    # dedupe key and never replaces occurred_at (نظام #7).
    if published_at is not None:
        published = _validate_iso8601(published_at)
        if published is None:
            raise IntakeError('published_at must be an ISO-8601 date with explicit timezone')
    else:
        published = extract_published_at(payload)
    return {
        'event_key': event_key,
        'source': src,
        'kind': knd,
        'external_id': ext,
        'payload_text': clean,
        'occurred_at': str(occurred_at or _now_iso())[:80],
        'published_at': published,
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
        self._max_seen = min(MAX_SEEN_KEYS, max(100, int(max_seen_keys)))
        self.store_path = Path(store_path).expanduser() if store_path else None
        self._seen: dict[str, str] = self._load_seen()
        self.accepted: list[dict] = []
        self.rejected_duplicates = 0

    def _read_seen_locked(self) -> dict[str, str]:
        """Read the latest dedupe index while the caller holds path_lock()."""
        if self.store_path is None:
            return {}
        if has_reparse_component(self.store_path):
            raise IntakeError("event intake store path contains a redirected component")
        try:
            if not self.store_path.exists():
                return {}
            if not self.store_path.is_file():
                raise IntakeError("event intake store path is not a regular file")
            if self.store_path.stat().st_size > MAX_SEEN_STORE_BYTES:
                raise IntakeError("event intake dedupe store exceeds the 2 MiB limit")
            with self.store_path.open("rb") as stream:
                raw = stream.read(MAX_SEEN_STORE_BYTES + 1)
            if len(raw) > MAX_SEEN_STORE_BYTES:
                raise IntakeError("event intake dedupe store exceeds the 2 MiB limit")
            if has_reparse_component(self.store_path):
                raise IntakeError("event intake store path changed while reading")
            data = json.loads(raw.decode("utf-8"))
        except IntakeError:
            raise
        except (OSError, UnicodeError, ValueError, TypeError, RecursionError):
            raise IntakeError("event intake dedupe store is unreadable") from None
        if type(data) is not dict:
            raise IntakeError("event intake dedupe store has an invalid shape")
        cleaned: dict[str, str] = {}
        for key, timestamp in list(data.items())[-self._max_seen:]:
            if type(key) is not str or not 1 <= len(key) <= 300:
                raise IntakeError("event intake dedupe store contains an invalid key")
            if type(timestamp) is not str or len(timestamp) > 80:
                raise IntakeError("event intake dedupe store contains an invalid timestamp")
            cleaned[key] = timestamp
        return cleaned

    def _load_seen(self) -> dict[str, str]:
        if self.store_path is None:
            return {}
        try:
            with path_lock(self.store_path):
                return self._read_seen_locked()
        except IntakeError:
            raise
        except OSError:
            raise IntakeError("event intake dedupe store could not be opened safely") from None

    def _persist_seen_locked(self, seen: dict[str, str]) -> None:
        """Atomically persist a validated bounded index; caller holds path_lock()."""
        if self.store_path is None:
            return
        temporary = None
        try:
            if has_reparse_component(self.store_path):
                raise IntakeError("event intake store path contains a redirected component")
            self.store_path.parent.mkdir(parents=True, exist_ok=True)
            if has_reparse_component(self.store_path) or has_reparse_component(self.store_path.parent):
                raise IntakeError("event intake store parent contains a redirected component")
            encoded = json.dumps(
                seen, ensure_ascii=False, allow_nan=False, separators=(",", ":")
            ).encode("utf-8")
            if len(encoded) > MAX_SEEN_STORE_BYTES:
                raise IntakeError("event intake dedupe store exceeds the 2 MiB limit")
            fd, temporary_name = tempfile.mkstemp(
                prefix=f".{self.store_path.name}.", suffix=".tmp",
                dir=str(self.store_path.parent)
            )
            temporary = Path(temporary_name)
            with os.fdopen(fd, "wb") as stream:
                stream.write(encoded)
                stream.flush()
                os.fsync(stream.fileno())
            if has_reparse_component(temporary) or has_reparse_component(self.store_path):
                raise IntakeError("event intake store destination changed while saving")
            os.replace(temporary, self.store_path)
            temporary = None
            if os.name == "posix":
                try:
                    directory_fd = os.open(
                        self.store_path.parent,
                        os.O_RDONLY | getattr(os, "O_DIRECTORY", 0)
                    )
                    try:
                        os.fsync(directory_fd)
                    finally:
                        os.close(directory_fd)
                except OSError:
                    pass
        except IntakeError:
            raise
        except OSError:
            raise IntakeError("event intake dedupe checkpoint could not be saved") from None
        finally:
            if temporary is not None:
                try:
                    temporary.unlink(missing_ok=True)
                except OSError:
                    pass

    def _persist_seen(self) -> None:
        if self.store_path is None:
            return
        try:
            with self._lock, path_lock(self.store_path):
                self._persist_seen_locked(self._seen)
        except OSError:
            raise IntakeError("event intake dedupe checkpoint could not be saved") from None

    def submit(self, *, source: str, kind: str, payload: Any,
               external_id: str = '', occurred_at: str | None = None,
               published_at: str | None = None) -> dict | None:
        """يستقبل حدثًا: يرجع الحدث المطبَّع إن قُبل، أو None إن كان مكررًا.

        لا يرفع استثناء على التكرار — التكرار حالة متوقعة لا خطأ.
        """
        event = normalize_external_event(
            source=source, kind=kind, payload=payload,
            external_id=external_id, occurred_at=occurred_at,
            published_at=published_at)
        with self._lock:
            if self.store_path is None:
                latest = self._seen
                if event['event_key'] in latest:
                    self.rejected_duplicates += 1
                    return None
                updated = dict(latest)
                updated[event['event_key']] = event['received_at']
                if len(updated) > self._max_seen:
                    for key in list(updated)[:len(updated) - self._max_seen]:
                        del updated[key]
            else:
                # Reload the index under the same OS-backed lock used for
                # replacement; separate VEIO processes cannot accept the same
                # source event from stale in-memory caches.
                with path_lock(self.store_path):
                    latest = self._read_seen_locked()
                    if event['event_key'] in latest:
                        self._seen = latest
                        self.rejected_duplicates += 1
                        return None
                    updated = dict(latest)
                    updated[event['event_key']] = event['received_at']
                    if len(updated) > self._max_seen:
                        for key in list(updated)[:len(updated) - self._max_seen]:
                            del updated[key]
                    self._persist_seen_locked(updated)
            self._seen = updated
            self.accepted.append(event)
            del self.accepted[:-200]
        self._bus.publish('integration.event_received',
                          {'source': event['source'], 'kind': event['kind'],
                           'event_key': event['event_key']},
                          source='event_intake')
        return event

    def _refresh_seen_locked(self) -> None:
        if self.store_path is None:
            return
        try:
            with path_lock(self.store_path):
                self._seen = self._read_seen_locked()
        except IntakeError:
            raise
        except OSError:
            raise IntakeError("event intake dedupe store could not be refreshed safely") from None

    def seen_count(self) -> int:
        with self._lock:
            self._refresh_seen_locked()
            return len(self._seen)

    def is_duplicate(self, event_key: str) -> bool:
        with self._lock:
            self._refresh_seen_locked()
            return str(event_key) in self._seen
