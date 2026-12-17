# -*- coding: utf-8 -*-
"""نسخ احتياطي محلي لإعدادات الرفيق.

نسخ محصورة العدد في مجلد محلي على جهاز الخادم فقط، بلا
رفع سحابي ولا شبكة. كل نسخة بصيغة ثابتة قابلة للتحقق
(بصمة محتوى) قبل الاستعادة.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass

_MAX_COPIES = 5


@dataclass(frozen=True)
class BackupCopy:
    """نسخة: معرف زمني، محتوى JSON، بصمة SHA-256 قصيرة."""

    stamp: str
    payload: str
    fingerprint: str

    def valid(self) -> bool:
        return self.fingerprint == hashlib.sha256(self.payload.encode("utf-8")).hexdigest()[:16]


class LocalBackupVault:
    """خزنة نسخ في الذاكرة تمثل مجلدًا محليًا (تبديل لاحق بإدخال/إخراج حقيقي)."""

    def __init__(self, max_copies: int = _MAX_COPIES) -> None:
        if max_copies <= 0:
            raise ValueError("سقف النسخ يجب أن يكون موجبًا")
        self._max = max_copies
        self._copies: list[BackupCopy] = []

    def save(self, settings: dict[str, object], stamp: str) -> BackupCopy:
        """حفظ نسخة جديدة: يُحذف الأقدم عند تجاوز السقف."""
        if not isinstance(settings, dict):
            raise TypeError("الإعدادات يجب أن تكون قاموسًا")
        payload = json.dumps(settings, ensure_ascii=False, sort_keys=True)
        fingerprint = hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]
        copy = BackupCopy(stamp, payload, fingerprint)
        # بلا نسخ مكررة بنفس البصمة
        if any(c.fingerprint == fingerprint for c in self._copies):
            return copy
        self._copies.append(copy)
        while len(self._copies) > self._max:
            self._copies.pop(0)
        return copy

    def restore(self, fingerprint: str) -> dict[str, object] | None:
        """استعادة نسخة ببصمتها بعد التحقق من سلامتها."""
        for c in self._copies:
            if c.fingerprint == fingerprint:
                if not c.valid():
                    return None  # نسخة تالفة: رفض صامت للنسخة لا للاستعادة
                return json.loads(c.payload)
        return None

    def list_copies(self) -> list[tuple[str, str]]:
        """قائمة (طابع، بصمة) من الأحدث للأقدم."""
        return [(c.stamp, c.fingerprint) for c in reversed(self._copies)]

    def count(self) -> int:
        return len(self._copies)

    def clear(self) -> None:
        self._copies.clear()
