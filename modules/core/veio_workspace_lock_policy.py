# -*- coding: utf-8 -*-
"""سياسة قفل مساحة العمل (S-ADJ) — مالك واحد وصلاحية بالدورات.

عمليتان على ملف واحد تفسدان؛ هذه السياسة تدير قفلًاوحيدًا
بمالك وصلاحية بعدد دورات مرر، مع سطو على القفل البائد
فقط — حتمية بلا ساعة ولا I/O.

العقد:
- القفل: مالك (معرف ≥2) وصلاحية (دورات 1-600).
- الاستحواذ: مقفول بمالك آخر حي ⇒ رفض؛ منتهي الصلاحية ⇒ سطو مسموح.
- التجديد: المالك الحالي يجدد فقط؛ الغريب يرفض.
- الإفراج: المالك فقط — الغريب يرفض.
"""
from __future__ import annotations

__all__ = ["WorkspaceLockPolicy", "LockError", "MIN_TTL", "MAX_TTL"]


MIN_TTL = 1
MAX_TTL = 600


class LockError(ValueError):
    """قفل تالف — رسائل عربية."""


class WorkspaceLockPolicy:
    """سياسة قفل مساحة عمل — حتمية."""

    def __init__(self) -> None:
        self._owner: "str" = None
        self._expires_at: int = 0
        self._steals = 0

    @staticmethod
    def _clean_owner(owner: object) -> str:
        if not isinstance(owner, str):
            raise LockError(f"المالك نص: {owner!r}")
        text = owner.strip()
        if len(text) < 2 or len(text) > 60:
            raise LockError(f"معرف مالك غير صالح: {owner!r}")
        return text

    @staticmethod
    def _clean_ttl(ttl: object) -> int:
        if not isinstance(ttl, int) or isinstance(ttl, bool) \
                or not (MIN_TTL <= ttl <= MAX_TTL):
            raise LockError(f"الصلاحية بين {MIN_TTL} و{MAX_TTL} دورة: {ttl!r}")
        return ttl

    def acquire(self, owner: object, cycle: object, ttl: object) -> "dict":
        """يستحوذ على القفل — البائد يُسطو عليه، الحي يرفض الغريب."""
        owner_text = self._clean_owner(owner)
        if not isinstance(cycle, int) or isinstance(cycle, bool) or cycle < 0:
            raise LockError(f"الدورة عدد غير سالب: {cycle!r}")
        ttl_value = self._clean_ttl(ttl)
        if self._owner is not None and cycle < self._expires_at:
            if self._owner == owner_text:
                return {"action": "renewed", "expires_at": self._expires_at}
            return {"action": "denied",
                    "reason": f"مقفول لـ {self._owner} حتى دورة {self._expires_at}",
                    "expires_at": self._expires_at}
        if self._owner is not None and self._owner != owner_text:
            self._steals += 1
        self._owner = owner_text
        self._expires_at = cycle + ttl_value
        return {"action": "acquired", "expires_at": self._expires_at}

    def release(self, owner: object, cycle: object) -> "dict":
        """يفرج عن القفل — المالك فقط."""
        owner_text = self._clean_owner(owner)
        if not isinstance(cycle, int) or isinstance(cycle, bool) or cycle < 0:
            raise LockError(f"الدورة عدد غير سالب: {cycle!r}")
        if self._owner is None:
            return {"action": "noop", "reason": "لا قفل قائم"}
        if self._owner != owner_text:
            return {"action": "denied", "reason": f"القفل لـ {self._owner}"}
        self._owner = None
        self._expires_at = 0
        return {"action": "released"}

    def holder(self, cycle: object) -> "dict":
        """من حائز القفل الآن (باعتبار الصلاحية)؟"""
        if not isinstance(cycle, int) or isinstance(cycle, bool) or cycle < 0:
            raise LockError(f"الدورة عدد غير سالب: {cycle!r}")
        if self._owner is not None and cycle < self._expires_at:
            return {"owner": self._owner, "expires_at": self._expires_at}
        return {"owner": None, "expires_at": None}

    def stats(self) -> "dict":
        return {"steals": self._steals,
                "locked": self._owner is not None}
