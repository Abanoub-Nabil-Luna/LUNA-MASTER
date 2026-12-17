# -*- coding: utf-8 -*-
"""سياسة تلخيص الإشعارات (S-ADJ) — فوري أم ملخّص حتمي.

إشعارات كثيرة تزعج؛ هذه السياسة تقرر لكل إشعار: فوري
أو مؤجل لتلخيص، بحسب أولويته وعدد المؤجلين الحالي —
بعدّادات مررة لا ساعة — حتمية بلا I/O.

العقد:
- الأولويات: critical (فوري دائمًا)، high (فوري حتى امتلاء
  التلخيص؟ لا — high فوري)، normal/low (تؤجل إلى الملخص).
- الملخص: حد مؤجلين (افتراضي 8) — الامتلاء يجبر flush.
- القرار: {action: immediate|defer|flush، deferred_count}.
- إدخال تالف ⇒ خطأ صريح.
"""
from __future__ import annotations

__all__ = ["NotificationDigestPolicy", "DigestError",
           "PRIORITIES", "IMMEDIATE_PRIORITIES", "DEFAULT_DIGEST_LIMIT"]


PRIORITIES = ("critical", "high", "normal", "low")
IMMEDIATE_PRIORITIES = frozenset(("critical", "high"))
DEFAULT_DIGEST_LIMIT = 8


class DigestError(ValueError):
    """سياسة تلخيص تالفة — رسائل عربية."""


class NotificationDigestPolicy:
    """سياسة إشعارات: فوري أو ملخّص — حتمية."""

    def __init__(self, digest_limit: object = DEFAULT_DIGEST_LIMIT) -> None:
        if not isinstance(digest_limit, int) or isinstance(digest_limit, bool) \
                or not (1 <= digest_limit <= 50):
            raise DigestError(f"حد الملخص بين 1 و50: {digest_limit!r}")
        self._limit = digest_limit
        self._deferred = 0

    @property
    def deferred_count(self) -> int:
        return self._deferred

    def decide(self, priority: object) -> "dict":
        """يقرر مصير إشعار بأولويته — التالف يرفض."""
        priority_text = priority.strip().lower() if isinstance(priority, str) else ""
        if priority_text not in PRIORITIES:
            raise DigestError(f"أولوية غير معروفة: {priority!r}")
        if priority_text in IMMEDIATE_PRIORITIES:
            return {"action": "immediate", "reason": "أولوية عاجلة",
                    "deferred_count": self._deferred}
        if self._deferred >= self._limit:
            self._flush()
            self._deferred = 1
            return {"action": "flush_then_defer", "reason": "الملخص امتلأ فأُفرغ",
                    "deferred_count": self._deferred}
        self._deferred += 1
        return {"action": "defer", "reason": "أولوية عادية — إلى الملخص",
                "deferred_count": self._deferred}

    def flush(self) -> int:
        """يفرغ الملخص ويعيد عدد المؤجلين المفرغين."""
        flushed = self._deferred
        self._deferred = 0
        return flushed

    def _flush(self) -> "None":
        self._deferred = 0

    def stats(self) -> "dict":
        return {"limit": self._limit, "deferred": self._deferred,
                "immediate_priorities": sorted(IMMEDIATE_PRIORITIES)}
