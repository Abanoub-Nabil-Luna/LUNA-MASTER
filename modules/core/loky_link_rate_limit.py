# -*- coding: utf-8 -*-
"""حد معدل الطلبات للخادم المحلي (نافذة منزلقة).

حماية الخادم المحلي من طوفان طلبات الرفيق: نافذة منزلقة
بثوانٍ، سقف طلبات لكل مفتاح (جهاز/نقطة نهاية)، ورفض صريح
مع زمن إعادة المحاولة. لا شبكة — منطق محلي صرف.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field


@dataclass
class RateLimitState:
    """حالة نافذة لكل مفتاح."""

    hits: list[float] = field(default_factory=list)
    blocked_until: float = 0.0


class SlidingRateLimiter:
    """محدد معدل بنافذة منزلقة وحظر مؤقت عند التجاوز."""

    def __init__(self, max_hits: int = 60, window_seconds: float = 60.0, block_seconds: float = 30.0) -> None:
        if max_hits <= 0 or window_seconds <= 0 or block_seconds < 0:
            raise ValueError("قيم حد معدل غير صالحة")
        self._max = max_hits
        self._window = window_seconds
        self._block = block_seconds
        self._states: dict[str, RateLimitState] = {}

    def allow(self, key: str, now: float | None = None) -> tuple[bool, float]:
        """قرار طلب: (مسموح، ثوانٍ حتى إعادة المحاولة إن رُفض)."""
        now_v = time.time() if now is None else now
        if not key:
            raise ValueError("مفتاح فارغ")
        st = self._states.setdefault(key, RateLimitState())
        if now_v < st.blocked_until:
            return False, round(st.blocked_until - now_v, 2)
        # إسقاط ما خارج النافذة
        cutoff = now_v - self._window
        st.hits = [h for h in st.hits if h > cutoff]
        if len(st.hits) >= self._max:
            st.blocked_until = now_v + self._block
            return False, round(self._block, 2)
        st.hits.append(now_v)
        return True, 0.0

    def hits_in_window(self, key: str, now: float | None = None) -> int:
        now_v = time.time() if now is None else now
        st = self._states.get(key)
        if st is None:
            return 0
        cutoff = now_v - self._window
        return sum(1 for h in st.hits if h > cutoff)

    def reset(self, key: str) -> bool:
        return self._states.pop(key, None) is not None

    def active_keys(self) -> int:
        return len(self._states)
