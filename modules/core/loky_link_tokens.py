# -*- coding: utf-8 -*-
"""رموز الربط المؤقتة بين الرفيق والخادم المحلي.

رموز قصيرة الأجل تُستبدل عند كل إقران، وتُفحص بصمة الجهاز
قبل أي منح. لا أسرار دائمة ولا شبكة هنا — منطق محلي صرف.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
import time
from dataclasses import dataclass

DEFAULT_TTL_SECONDS = 300
_MAX_ACTIVE_TOKENS = 32


@dataclass(frozen=True)
class LinkToken:
    """رمز ربط: قيمة، بصمة جهاز، زمن انتهاء."""

    value: str
    device_fingerprint: str
    expires_at: float

    def expired(self, now: float | None = None) -> bool:
        now_v = time.time() if now is None else now
        return now_v >= self.expires_at


class LinkTokenStore:
    """مخزن رموز الربط بعمر افتراضي وسقف عدد محصور."""

    def __init__(self, ttl_seconds: int = DEFAULT_TTL_SECONDS, max_active: int = _MAX_ACTIVE_TOKENS) -> None:
        if ttl_seconds <= 0:
            raise ValueError("عمر الرمز يجب أن يكون موجبًا")
        if max_active <= 0:
            raise ValueError("السقف يجب أن يكون موجبًا")
        self._ttl = ttl_seconds
        self._max = max_active
        self._tokens: dict[str, LinkToken] = {}

    def issue(self, device_fingerprint: str, now: float | None = None) -> LinkToken:
        """إصدار رمز جديد لجهاز: يبطل الرمز السابق لنفس البصمة."""
        if not device_fingerprint or len(device_fingerprint) < 8:
            raise ValueError("بصمة الجهاز قصيرة أو فارغة")
        now_v = time.time() if now is None else now
        # إبطال الرموز السابقة لنفس الجهاز
        for k in list(self._tokens):
            t = self._tokens[k]
            if t.device_fingerprint == device_fingerprint:
                del self._tokens[k]
        self._sweep(now_v)
        if len(self._tokens) >= self._max:
            raise RuntimeError("سقف الرموز النشطة ممتلئ")
        token = LinkToken(
            value=secrets.token_urlsafe(24),
            device_fingerprint=device_fingerprint,
            expires_at=now_v + self._ttl,
        )
        self._tokens[token.value] = token
        return token

    def redeem(self, token_value: str, device_fingerprint: str, now: float | None = None) -> bool:
        """استبدال رمز: يجب مطابقة البصمة وعدم الانتهاء، ويُستبدل مرة واحدة."""
        now_v = time.time() if now is None else now
        token = self._tokens.get(token_value)
        if token is None:
            return False
        if token.expired(now_v):
            del self._tokens[token_value]
            return False
        if not hmac.compare_digest(token.device_fingerprint, device_fingerprint):
            return False
        del self._tokens[token_value]  # استخدام مرة واحدة
        return True

    def _sweep(self, now: float) -> int:
        """حذف المنتهي؛ يعيد عدد المحذوف."""
        expired = [k for k, t in self._tokens.items() if t.expired(now)]
        for k in expired:
            del self._tokens[k]
        return len(expired)

    def active_count(self) -> int:
        return len(self._tokens)

    def fingerprint_hash(self, fingerprint: str) -> str:
        """بصمة مُجزّأة للتسجيل الآمن (لا نخزن البصمة الخام في السجل)."""
        return hashlib.sha256(fingerprint.encode("utf-8")).hexdigest()[:16]
