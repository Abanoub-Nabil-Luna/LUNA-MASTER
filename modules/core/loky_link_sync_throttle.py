# -*- coding: utf-8 -*-
"""خنق مزامنة محلي — النظام #21 (محلي فقط).

فترات أدنى بين عمليات المزامنة لكل نوع، تأخير تدريجي عند
الفشل المتكرر، وإعادة ضبط عند النجاح. حتمي بلا نوم فعلي.
"""

from __future__ import annotations

from typing import Any, Dict

BASE_INTERVAL_MS = 5_000
BACKOFF_FACTOR = 2
MAX_BACKOFF_MS = 300_000


class SyncThrottle:
    """خنق لكل نوع: آخر وقت مسموح وفترة حالية."""

    def __init__(self, base_interval_ms: int = BASE_INTERVAL_MS):
        if not isinstance(base_interval_ms, int) or base_interval_ms < 500:
            raise ValueError("الفترة الأساسية ≥ 500 مللي ثانية")
        self.base = base_interval_ms
        self._last_ms: Dict[str, int] = {}
        self._current: Dict[str, int] = {}
        self._fails: Dict[str, int] = {}

    def can_run(self, kind: str, now_ms: int) -> bool:
        """هل مرت الفترة الحالية منذ آخر تشغيل مسموح؟"""
        cur = self._current.get(kind, self.base)
        last = self._last_ms.get(kind)
        return last is None or now_ms - last >= cur

    def mark_run(self, kind: str, now_ms: int) -> None:
        """تسجيل تشغيل مسموح الآن."""
        self._last_ms[kind] = now_ms

    def mark_failure(self, kind: str) -> int:
        """فشل: مضاعفة الفترة حتى السقف؛ يعيد الفترة الجديدة."""
        self._fails[kind] = self._fails.get(kind, 0) + 1
        cur = self._current.get(kind, self.base)
        nxt = min(cur * BACKOFF_FACTOR, MAX_BACKOFF_MS)
        self._current[kind] = nxt
        return nxt

    def mark_success(self, kind: str) -> int:
        """نجاح: إعادة الفترة الأساسية وتصفير عدّاد الفشل."""
        self._fails[kind] = 0
        self._current[kind] = self.base
        return self.base

    def current_interval(self, kind: str) -> int:
        return self._current.get(kind, self.base)

    def failure_count(self, kind: str) -> int:
        return self._fails.get(kind, 0)

    def wait_ms(self, kind: str, now_ms: int) -> int:
        """كم تبقى حتى التشغيل المسموح (0 إنه الآن)."""
        cur = self._current.get(kind, self.base)
        last = self._last_ms.get(kind)
        if last is None:
            return 0
        remain = cur - (now_ms - last)
        return max(0, remain)
