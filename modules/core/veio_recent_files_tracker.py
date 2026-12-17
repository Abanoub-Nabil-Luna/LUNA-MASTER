# -*- coding: utf-8 -*-
"""تتبع الملفات الأخيرة (S-ADJ) — سجل فتح حتمي مع إزالة التكرار.

«الأخيرة» في قائمة ملفات تحتاج ترتيبًا حتميًا: الأحدث أولًا بلا
تكرار، مع سقف وسجلات محذوفة صريحة؛ هذا المتتبع يفعل ذلك من طوابع
مرّرة — بلا ساعة داخلية وبلا I/O.

العقد:
- فتح ملف مرة ثانية يرقّيه للأعلى (يحذف الظهور القديم) — لا تكرار.
- السقف الافتراضي 20؛ الفائض يُطرد من الأسفل ويُحصى.
- المسار الفارغ أو غير النصي ⇒ خطأ صريح؛ الطوابع غير الصالحة ⇒ خطأ.
- snapshot يعيد [(path, ts)] بالترتيب + عدّ المطروحين.
"""
from __future__ import annotations

from dataclasses import dataclass

from modules.core.veio_event_query import parse_ts

__all__ = ["RecentTracker", "RecentEntry", "DEFAULT_LIMIT", "MAX_LIMIT"]

DEFAULT_LIMIT = 20
MAX_LIMIT = 200


class TrackerError(ValueError):
    """تتبع أخيرة غير صالح — رسائل عربية."""


@dataclass(frozen=True)
class RecentEntry:
    """إدخال سجل: مسار + آخر فتح."""

    path: str
    opened_at: str

    def to_dict(self) -> "dict":
        return {"path": self.path, "opened_at": self.opened_at}


class RecentTracker:
    """متتبع ملفات أخيرة: ترقية عند إعادة الفتح + إخلاء بالسقف."""

    def __init__(self, limit: int = DEFAULT_LIMIT) -> None:
        if not isinstance(limit, int) or isinstance(limit, bool) or not (1 <= limit <= MAX_LIMIT):
            raise TrackerError(f"السقف بين 1 و{MAX_LIMIT}: {limit!r}")
        self._limit = limit
        self._order: "list" = []  # أحدث أولًا: [(path, ts)]
        self._index: "dict" = {}
        self._evicted: "list" = []

    def record_open(self, path: object, opened_at: str) -> dict:
        """يسجل فتحًا — يعيد (rank, reopened) حتميًا."""
        text = str(path).strip() if isinstance(path, str) else ""
        if not text:
            raise TrackerError("المسار مطلوب")
        if parse_ts(opened_at) is None:
            raise TrackerError(f"طابع الفتح غير صالح: {opened_at!r}")
        reopened = text in self._index
        if reopened:
            position = self._index[text]
            del self._order[position]
            self._reindex()
        self._order.insert(0, (text, opened_at))
        self._reindex()
        while len(self._order) > self._limit:
            dropped = self._order.pop()
            self._evicted.append(dropped[0])
            self._reindex()
        return {"rank": 1, "reopened": reopened, "size": len(self._order)}

    def _reindex(self) -> None:
        self._index = {entry[0]: position for position, entry in enumerate(self._order)}

    def snapshot(self) -> "list":
        """الترتيب الحالي — أحدث أولًا."""
        return [RecentEntry(path=path, opened_at=stamp).to_dict()
                for path, stamp in self._order]

    def evicted_paths(self) -> "list":
        return list(self._evicted)

    def rank_of(self, path: object) -> int:
        """ترتيب ملف (1 = الأحدث) — الغائب يرفض."""
        text = str(path).strip()
        if text not in self._index:
            raise TrackerError(f"مسار غير متتبع: {text!r}")
        return self._index[text] + 1
