# -*- coding: utf-8 -*-
"""مخزن جلسات أجهزة الرفيق (محلي صرف).

جلسة = جهاز + رمز مؤقت + انتهاء. إنشاء باستبدال القديم،
تحقق قبل كل عملية، تنظيف منتهي، وسقف جلسات متزامنة.
"""

from __future__ import annotations

import secrets
import time
from dataclasses import dataclass

_MAX_SESSIONS = 16
_DEFAULT_TTL = 900.0  # 15 دقيقة


@dataclass(frozen=True)
class Session:
    """جلسة جهاز: معرف الجهاز، رمز، إنشاء، انتهاء."""

    device_id: str
    token: str
    created_at: float
    expires_at: float

    def expired(self, now: float) -> bool:
        return now >= self.expires_at


class SessionStore:
    """مخزن جلسات بسقف و TTL محصور."""

    def __init__(self, ttl_seconds: float = _DEFAULT_TTL, max_sessions: int = _MAX_SESSIONS) -> None:
        if ttl_seconds <= 0 or max_sessions <= 0:
            raise ValueError("قيم جلسات غير صالحة")
        self._ttl = ttl_seconds
        self._max = max_sessions
        self._sessions: dict[str, Session] = {}  # token -> Session

    def create(self, device_id: str, now: float | None = None) -> Session:
        """جلسة جديدة للجهاز: تُبطل جلسته السابقة."""
        if not device_id:
            raise ValueError("معرف جهاز فارغ")
        now_v = time.time() if now is None else now
        for tok in [t for t, s in self._sessions.items() if s.device_id == device_id]:
            del self._sessions[tok]
        self._sweep(now_v)
        if len(self._sessions) >= self._max:
            # أطرف جلسة (الأقرب للانتهاء) تُطرد
            victim = min(self._sessions, key=lambda t: self._sessions[t].expires_at)
            del self._sessions[victim]
        s = Session(
            device_id=device_id,
            token=secrets.token_urlsafe(24),
            created_at=now_v,
            expires_at=now_v + self._ttl,
        )
        self._sessions[s.token] = s
        return s

    def validate(self, token: str, device_id: str, now: float | None = None) -> bool:
        """تحقق جلسة: الرمز موجود، غير منتهٍ، والجهاز مطابق."""
        now_v = time.time() if now is None else now
        s = self._sessions.get(token)
        if s is None:
            return False
        if s.expired(now_v):
            del self._sessions[token]
            return False
        if s.device_id != device_id:
            return False
        return True

    def revoke(self, token: str) -> bool:
        return self._sessions.pop(token, None) is not None

    def revoke_device(self, device_id: str) -> int:
        """سحب كل جلسات جهاز: يعيد عدد المسحوب."""
        tokens = [t for t, s in self._sessions.items() if s.device_id == device_id]
        for t in tokens:
            del self._sessions[t]
        return len(tokens)

    def _sweep(self, now: float) -> int:
        expired = [t for t, s in self._sessions.items() if s.expired(now)]
        for t in expired:
            del self._sessions[t]
        return len(expired)

    def active_count(self) -> int:
        return len(self._sessions)

    def devices(self) -> list[str]:
        return sorted({s.device_id for s in self._sessions.values()})
