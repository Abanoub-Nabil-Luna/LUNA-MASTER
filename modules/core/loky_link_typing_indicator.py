# -*- coding: utf-8 -*-
"""مؤشر كتابة محلي — النظام #21 (محلي فقط).

إشارة «يكتب الآن…» لكل محادثة: تشغيل بانتهاء تلقائي
بمهلة، منع تكرار، وحصر المحادثات المتتبعة.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

DEFAULT_TTL_MS = 6_000
MAX_TRACKED = 100


class TypingIndicatorError(ValueError):
    """خطأ تحقق في مؤشر الكتابة."""


class TypingIndicator:
    """مؤشر كتابة بمهلة انتهاء تلقائية لكل محادثة."""

    def __init__(self, ttl_ms: int = DEFAULT_TTL_MS):
        if not isinstance(ttl_ms, int) or not 1_000 <= ttl_ms <= 60_000:
            raise TypingIndicatorError("المهلة 1..60 ثانية")
        self.ttl = ttl_ms
        self._active: Dict[str, int] = {}  # conv_id -> بدأ عند

    def start(self, conv_id: str, now_ms: int) -> bool:
        """تشغيل مؤشر؛ نشط أصلًا يعيد False (لا تكرار)."""
        if not conv_id or len(conv_id) > 64:
            raise TypingIndicatorError("معرّف محادثة غير صالح")
        self._expire(now_ms)
        if conv_id in self._active:
            return False
        if len(self._active) >= MAX_TRACKED:
            raise TypingIndicatorError("بلغ المتتبع حده الأقصى")
        self._active[conv_id] = int(now_ms)
        return True

    def stop(self, conv_id: str) -> bool:
        """إيقاف يدوي (أُرسلت الرسالة)."""
        return self._active.pop(conv_id, None) is not None

    def is_typing(self, conv_id: str, now_ms: int) -> bool:
        """هل يكتب الآن؟ (المهلة تنتهي تلقائيًا)"""
        self._expire(now_ms)
        return conv_id in self._active

    def _expire(self, now_ms: int) -> None:
        dead = [c for c, t in self._active.items()
                if now_ms - t >= self.ttl]
        for c in dead:
            del self._active[c]

    def active_count(self, now_ms: int) -> int:
        self._expire(now_ms)
        return len(self._active)

    def remaining_ms(self, conv_id: str, now_ms: int) -> Optional[int]:
        """كم تبقى من المهلة، أو None إن غير نشط."""
        if conv_id not in self._active:
            return None
        return max(0, self.ttl - (now_ms - self._active[conv_id]))
