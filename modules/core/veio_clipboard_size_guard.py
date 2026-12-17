# -*- coding: utf-8 -*-
"""حارس حجم الحافظة (S-ADJ) — حدود بايت وعناصر معلنة.

لصق كتل ضخمة يجمّد الواجهة؛ هذا الحارس يقرر قبول/رفض
محتوى حافظة بحجم بايت (UTF-8) وعدد عناصر معلنين —
حتمي بلا ساعة ولا I/O.

العقد:
- الحدود: max_bytes ≤ 5MB، max_items ≤ 200 (مررة).
- الحساب: len(نص.encode('utf-8')) — حسابي صرف بلا نظام ملفات.
- القرار: accept أو reject بسبب عربي (فارغ/حجم/عدد/نوع).
- الدفعات: عناصر متعددة — الفاقد يُعد ويُذكر.
"""
from __future__ import annotations

__all__ = ["ClipboardSizeGuard", "GuardError", "DEFAULT_MAX_BYTES", "DEFAULT_MAX_ITEMS"]


DEFAULT_MAX_BYTES = 1024 * 1024  # 1MB
DEFAULT_MAX_ITEMS = 20
ABS_MAX_BYTES = 5 * 1024 * 1024  # 5MB


class GuardError(ValueError):
    """حد حافظة تالف — رسائل عربية."""


class ClipboardSizeGuard:
    """حارس حجم حافظة — حتمي."""

    def __init__(self, max_bytes: object = DEFAULT_MAX_BYTES,
                 max_items: object = DEFAULT_MAX_ITEMS) -> None:
        if not isinstance(max_bytes, int) or isinstance(max_bytes, bool) \
                or not (1 <= max_bytes <= ABS_MAX_BYTES):
            raise GuardError(f"حد البايت بين 1 و{ABS_MAX_BYTES}: {max_bytes!r}")
        if not isinstance(max_items, int) or isinstance(max_items, bool) \
                or not (1 <= max_items <= 200):
            raise GuardError(f"حد العناصر بين 1 و200: {max_items!r}")
        self._max_bytes = max_bytes
        self._max_items = max_items
        self._rejections: "list" = []

    @property
    def max_bytes(self) -> int:
        return self._max_bytes

    @property
    def max_items(self) -> int:
        return self._max_items

    @staticmethod
    def byte_length(text: object) -> int:
        """طول نص بالبايت UTF-8 — غير نصي ⇒ خطأ."""
        if not isinstance(text, str):
            raise GuardError(f"المحتوى نص: {type(text).__name__}")
        return len(text.encode("utf-8"))

    def check(self, content: object) -> "dict":
        """يفحص محتوى واحد — قرار مع سبب عربي."""
        if not isinstance(content, str):
            decision = {"action": "reject", "reason": "المحتوى ليس نصًا",
                        "bytes": 0}
            self._rejections.append(decision["reason"])
            return decision
        if not content:
            decision = {"action": "reject", "reason": "المحتوى فارغ", "bytes": 0}
            self._rejections.append(decision["reason"])
            return decision
        size = self.byte_length(content)
        if size > self._max_bytes:
            decision = {"action": "reject",
                        "reason": f"الحجم {size} يتجاوز {self._max_bytes}",
                        "bytes": size}
            self._rejections.append(decision["reason"])
            return decision
        return {"action": "accept", "reason": "ضمن الحدود", "bytes": size}

    def check_batch(self, contents: object) -> "dict":
        """يفحص دفعة — يقبل ما يتسع بالترتيب ويعد المرفوض."""
        if not isinstance(contents, (list, tuple)):
            raise GuardError("الدفعة قائمة")
        accepted = 0
        rejected = 0
        total_bytes = 0
        for content in contents:
            decision = self.check(content)
            if decision["action"] == "accept":
                accepted += 1
                total_bytes += decision["bytes"]
            else:
                rejected += 1
        if accepted > self._max_items:
            overflow = accepted - self._max_items
            accepted = self._max_items
            rejected += overflow
            self._rejections.append(f"تجاوز حد العناصر: {overflow}")
        return {"accepted": accepted, "rejected": rejected,
                "total_bytes": total_bytes}

    def rejections(self) -> "list":
        return list(self._rejections)
