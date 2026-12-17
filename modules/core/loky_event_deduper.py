# -*- coding: utf-8 -*-
"""مزيل تكرار الأحداث (S-ADJ) — بصمة حتمية وقائمة رفض بمهلة.

أحداث الواجهة تتكرر (نقر مزدوج، إعادة إرسال)؛ هذا المزيل يعطي كل
حدث بصمة من (النوع + المفتاح + الطابع المقطّع) ويرفض المكرر داخل
مهلة معلنة — التقطيع يجعل الأحداث المتطابقة منطقيًا متقاربة زمنيًا
نفس البصمة، حتميًا وبلا ساعة داخلية وبلا حالة شبكية.

العقد:
- بصمة = sha256(نوع|مفتاح|طابع مقطّع إلى مهلته) — سداسية سفلية.
- التكرار داخل المهلة نفسها ⇒ رفض مع البصمة الأصلية.
- حدث بلا نوع أو مفتاح ⇒ خطأ صريح (لا تخمين).
- الطابع غير القابل للتحليل ⇒ خطأ صريح (التقطيع يحتاج زمنًا صحيحًا).
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Iterable, Mapping

from modules.core.veio_event_query import parse_ts

__all__ = ["DedupError", "EventFingerprint", "EventDeduper"]


class DedupError(ValueError):
    """حدث غير قابل للبصمة — رسائل عربية صريحة."""


@dataclass(frozen=True)
class EventFingerprint:
    """بصمة حدث: تجزئة + نافذتها المقطّعة."""

    digest: str
    bucket: str
    event_type: str
    key: str


def fingerprint(event: Mapping, window_seconds: int) -> EventFingerprint:
    """يبني بصمة حدث — الحتمية كاملة عبر التشغيلات."""
    if not isinstance(event, Mapping):
        raise DedupError("الحدث ليس خريطة")
    event_type = str(event.get("type", "")).strip()
    key = str(event.get("key", "")).strip()
    if not event_type:
        raise DedupError("الحدث بلا نوع")
    if not key:
        raise DedupError("الحدث بلا مفتاح")
    stamp = parse_ts(event.get("ts"))
    if stamp is None:
        raise DedupError(f"طابع الحدث غير صالح: {event.get('ts')!r}")
    if not isinstance(window_seconds, int) or isinstance(window_seconds, bool) or window_seconds < 1:
        raise DedupError(f"مهلة غير صالحة: {window_seconds!r}")
    bucket_epoch = int(stamp.timestamp() // window_seconds) * window_seconds
    bucket_text = stamp.replace(
        microsecond=0
    ).fromtimestamp(bucket_epoch, tz=stamp.tzinfo).isoformat() if stamp.tzinfo else stamp.fromtimestamp(bucket_epoch).isoformat()
    raw = f"{event_type}|{key}|{bucket_text}"
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    return EventFingerprint(digest=digest, bucket=bucket_text, event_type=event_type, key=key)


class EventDeduper:
    """مزيل تكرار: يرى الأحداث بالترتيب ويحصي المرفوض."""

    def __init__(self, window_seconds: int = 5) -> None:
        if not isinstance(window_seconds, int) or isinstance(window_seconds, bool) or window_seconds < 1:
            raise DedupError(f"مهلة غير صالحة: {window_seconds!r}")
        self._window = window_seconds
        self._seen: dict = {}

    def admit(self, event: Mapping) -> dict:
        """يقبل أو يرفض حدثًا واحدًا — المكرر يعلن بصمته الأولى."""
        fp = fingerprint(event, self._window)
        if fp.digest in self._seen:
            return {"admitted": False, "digest": fp.digest,
                    "first_seen": self._seen[fp.digest]}
        self._seen[fp.digest] = fp.bucket
        return {"admitted": True, "digest": fp.digest, "first_seen": fp.bucket}

    def admit_all(self, events: Iterable) -> dict:
        """يمر على دفعة مرتبة زمنيًا — يعيد التقرير المجمع."""
        admitted = 0
        duplicates = 0
        digests: list = []
        for event in events:
            result = self.admit(event)
            if result["admitted"]:
                admitted += 1
            else:
                duplicates += 1
            digests.append(result["digest"])
        return {"admitted": admitted, "duplicates": duplicates, "total": admitted + duplicates}

    def seen_count(self) -> int:
        return len(self._seen)
