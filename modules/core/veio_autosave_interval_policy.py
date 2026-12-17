# -*- coding: utf-8 -*-
"""سياسة الفاصل للحفظ التلقائي (S-ADJ) — تراجع عند الفشل.

الحفظ التلقائي المتكرر يرهق القرص، والفاشل يزعج؛ هذه
السياسة تقرر (احفظ/تخطَّ/تراجع) بفواصل معلنة وتراجع مضاعف
بحد أقصى — بعدّادات مررة لا ساعة — حتمية بلا I/O.

العقد:
- الفاصل الأساس: 5-600 ثانية.
- الفشل المتتالي: الفاصل الفعلي = أساس × 2^فشل (بحد ×8)؛
  النجاح يصفّر العداد ويعيد الأساس.
- القرار: {action: save|skip|backoff، interval، failures}.
- الإدخال التالف ⇒ خطأ صريح.
"""
from __future__ import annotations

__all__ = ["AutosaveIntervalPolicy", "AutosaveError",
           "MIN_INTERVAL", "MAX_INTERVAL", "MAX_BACKOFF_FACTOR"]


MIN_INTERVAL = 5
MAX_INTERVAL = 600
MAX_BACKOFF_FACTOR = 8


class AutosaveError(ValueError):
    """سياسة حفظ تالفة — رسائل عربية."""


class AutosaveIntervalPolicy:
    """سياسة حفظ تلقائي بتراجع — حتمية."""

    def __init__(self, base_interval: object = 30, dirty_only: object = True) -> None:
        if not isinstance(base_interval, int) or isinstance(base_interval, bool) \
                or not (MIN_INTERVAL <= base_interval <= MAX_INTERVAL):
            raise AutosaveError(
                f"الفاصل الأساس بين {MIN_INTERVAL} و{MAX_INTERVAL} ثانية: {base_interval!r}")
        if not isinstance(dirty_only, bool):
            raise AutosaveError(f"dirty_only منطقي: {dirty_only!r}")
        self._base = base_interval
        self._dirty_only = dirty_only
        self._failures = 0

    @property
    def base_interval(self) -> int:
        return self._base

    @property
    def failures(self) -> int:
        return self._failures

    def effective_interval(self) -> int:
        """الفاصل الفعلي: أساس × 2^فشل بحد ×8 — حتمي."""
        factor = min(2 ** min(self._failures, 3), MAX_BACKOFF_FACTOR)
        return min(self._base * factor, MAX_INTERVAL)

    def decide(self, cycle: object, dirty: object = True) -> "dict":
        """قرار دورة حفظ — التالف يرفض."""
        if not isinstance(cycle, int) or isinstance(cycle, bool) or cycle < 0:
            raise AutosaveError(f"الدورة عدد غير سالب: {cycle!r}")
        if not isinstance(dirty, bool):
            raise AutosaveError(f"dirty منطقي: {dirty!r}")
        interval = self.effective_interval()
        if self._dirty_only and not dirty:
            return {"action": "skip", "reason": "لا تغييرات", "interval": interval,
                    "failures": self._failures}
        return {"action": "save", "reason": "مستحق", "interval": interval,
                "failures": self._failures}

    def record_success(self) -> "None":
        """نجاح حفظ: تصفير الفشل."""
        self._failures = 0

    def record_failure(self) -> "dict":
        """فشل حفظ: رفع العداد — سقف ×8."""
        self._failures += 1
        return {"failures": self._failures,
                "interval": self.effective_interval(),
                "capped": min(2 ** min(self._failures, 3), MAX_BACKOFF_FACTOR) == MAX_BACKOFF_FACTOR}
