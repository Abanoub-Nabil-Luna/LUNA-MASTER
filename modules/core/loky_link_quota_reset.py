# -*- coding: utf-8 -*-
"""تصفير حصص محلي — النظام #21 (محلي فقط).

جدولة تصفير حصص يومية/أسبوعية بطوابع حتمية، مع منع
التصفير المكرر في نفس الفترة. بلا مؤقتات ولا شبكة.
"""

from __future__ import annotations

from typing import Any, Dict

DAY_MS = 86_400_000
WEEK_MS = 7 * DAY_MS


class QuotaResetError(ValueError):
    """خطأ تحقق في تصفير الحصص."""


class QuotaResetSchedule:
    """جدول تصفير لكل نطاق: daily/weekly."""

    def __init__(self) -> None:
        self._last_reset: Dict[str, int] = {"daily": 0, "weekly": 0}

    def _check(self, scope: str) -> None:
        if scope not in ("daily", "weekly"):
            raise QuotaResetError("نطاق غير معروف: " + str(scope))

    def period_ms(self, scope: str) -> int:
        self._check(scope)
        return DAY_MS if scope == "daily" else WEEK_MS

    def due(self, scope: str, last_used_ts: int) -> bool:
        """هل فاتت فترة كاملة منذ آخر استخدام؟"""
        self._check(scope)
        return last_used_ts - self._last_reset[scope] >= self.period_ms(scope)

    def maybe_reset(self, scope: str, now_ts: int) -> bool:
        """تصفير إن استحققت الفترة؛ مكرر بنفس الفترة يرفض.

        يعيد True إن تم التصفير فعليًا.
        """
        self._check(scope)
        if now_ts - self._last_reset[scope] < self.period_ms(scope):
            return False
        self._last_reset[scope] = int(now_ts)
        return True

    def next_reset_in(self, scope: str, now_ts: int) -> int:
        """كم مللي ثانية حتى التصفير التالي."""
        self._check(scope)
        elapsed = now_ts - self._last_reset[scope]
        remain = self.period_ms(scope) - elapsed
        return max(0, remain)

    def last_reset(self, scope: str) -> int:
        self._check(scope)
        return self._last_reset[scope]

    def force_reset(self, scope: str, now_ts: int) -> None:
        """تصفير يدوي قسري (إداري) بغض النظر عن الفترة."""
        self._check(scope)
        self._last_reset[scope] = int(now_ts)
