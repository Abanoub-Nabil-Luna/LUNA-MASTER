# -*- coding: utf-8 -*-
"""محدد معدل الطلبات للرفيق (companion rate limit).

نافذة منزلقة لكل (جهاز، مسار): حد طلبات بالدقيقة. الرفض مغلق مع
"عدد الثواني حتى السماح" ليستخدمه العميل في RetryBudget بحكمة.
الذاكرة داخلية (dict) بحد أجهزة مغلق — تنظيف دوري مدمج.

ملاحظة حدودية: هذا محدد داخل العملية الواحدة؛ لا تخزين خارجي —
كافٍ لخادم محلي بعملية واحدة.
"""

from __future__ import annotations

import time
from collections import deque
from typing import Any, Dict, Optional, Tuple

DEFAULT_PER_MINUTE = 60
MAX_TRACKED_KEYS = 500  # (جهاز، مسار) كحد أقصى بالذاكرة


class CompanionRateLimiter:
    """محدد معدل بنافذة منزلقة دقيقة واحدة."""

    def __init__(self, per_minute: int = DEFAULT_PER_MINUTE, now=time.time):
        if not isinstance(per_minute, int) or isinstance(per_minute, bool) or per_minute <= 0:
            raise ValueError("per_minute عدد موجب")
        self.per_minute = per_minute
        self._now = now
        self._hits: Dict[Tuple[str, str], deque] = {}

    def allow(self, device_id: str, route: str) -> Dict[str, Any]:
        """قرار: مسموح الآن؟ يعيد allowed + retry_after_seconds عند الرفض."""
        if not isinstance(device_id, str) or not device_id.strip():
            return {"allowed": False, "reason": "معرف جهاز غير صالح", "retry_after_seconds": 60}
        if not isinstance(route, str) or not route.startswith("/"):
            return {"allowed": False, "reason": "مسار غير صالح", "retry_after_seconds": 60}
        if len(device_id) > 64:
            return {"allowed": False, "reason": "معرف جهاز أطول من الحد", "retry_after_seconds": 60}

        key = (device_id, route)
        now = self._now()
        q = self._hits.get(key)
        if q is None:
            self._evict_if_needed()
            q = deque()
            self._hits[key] = q

        # أطلق ما خرج من النافذة (60 ثانية).
        window_start = now - 60.0
        while q and q[0] <= window_start:
            q.popleft()

        if len(q) >= self.per_minute:
            # أول طلب مسموح تالٍ بعد خروج أقدم ضربة.
            retry_after = max(1, int(q[0] + 60.0 - now) + 1)
            return {
                "allowed": False,
                "reason": "تجاوزت حد المعدل (" + str(self.per_minute) + "/دقيقة) لمسار " + route,
                "retry_after_seconds": retry_after,
            }

        q.append(now)
        return {"allowed": True, "remaining": self.per_minute - len(q)}

    def used(self, device_id: str, route: str) -> int:
        """كم طلبًا في النافذة الحالية (للتشخيص)."""
        q = self._hits.get((device_id, route))
        if not q:
            return 0
        window_start = self._now() - 60.0
        while q and q[0] <= window_start:
            q.popleft()
        return len(q)

    def reset_device(self, device_id: str) -> int:
        """يصفر مسارات جهاز (أداة مالك). يعيد عدد المسارات المصفرة."""
        removed = 0
        for key in [k for k in self._hits if k[0] == device_id]:
            del self._hits[key]
            removed += 1
        return removed

    def tracked(self) -> int:
        self._cleanup_stale()
        return len(self._hits)

    # ---------- الداخلية ----------

    def _evict_if_needed(self) -> None:
        """يمنع نمو الذاكرة: عند الحد، أهجر أقدم نشاط."""
        if len(self._hits) < MAX_TRACKED_KEYS:
            return
        self._cleanup_stale()
        if len(self._hits) >= MAX_TRACKED_KEYS:
            # أهجر المفاتيح الأقدم ضربة (بساطة: أول 10% بترتيب الإدراج).
            victims = list(self._hits.keys())[: MAX_TRACKED_KEYS // 10]
            for v in victims:
                self._hits.pop(v, None)

    def _cleanup_stale(self) -> None:
        cutoff = self._now() - 60.0
        stale = [k for k, q in self._hits.items() if not q or q[-1] <= cutoff]
        for k in stale:
            self._hits.pop(k, None)


def default_rate_limits() -> Dict[str, int]:
    """حدود خاصة بمسار (تُطبق فوق الافتراضي عند الدمج)."""
    return {
        "/v1/attachments": 20,       # الرفع ثقيل
        "/v1/notifications": 120,    # السحب خفيف
        "/v1/companion/pulse": 240,  # النبضة أرخص
    }
