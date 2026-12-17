# -*- coding: utf-8 -*-
"""جدولة إعادة محاولة تسليم (تراجع + ضجيج + سقف).

لكل بند فاشل: محاولات، فاصل أسي بضجيج حتمي (بلا عشوائية
حقيقية — مشتق من المعرف)، وسقف محاولات يُسقط البند نهائيًا
مع تسجيله في قائمة مهجورة.
"""

from __future__ import annotations

from dataclasses import dataclass, field

_BASE_SECONDS = 30
_MAX_ATTEMPTS = 6
_MAX_DELAY = 3600


def _deterministic_noise(key: str) -> float:
    """ضجيج حتمي 0..0.25 مشتق من المفتاح (لا عشوائية حقيقية)."""
    h = 2166136261
    for c in key:
        h = ((h ^ ord(c)) * 16777619) & 0xFFFFFFFF
    return (h % 26) / 100.0


@dataclass
class RetryEntry:
    """بند إعادة محاولة: معرف، محاولات، موعد التالي."""

    item_id: str
    attempts: int = 0
    next_at: float = 0.0


class RetryScheduler:
    """مجدول إعادة محاولة بمهجورين وسقوف."""

    def __init__(
        self,
        base_seconds: int = _BASE_SECONDS,
        max_attempts: int = _MAX_ATTEMPTS,
        max_delay: int = _MAX_DELAY,
    ) -> None:
        if base_seconds <= 0 or max_attempts <= 0 or max_delay < base_seconds:
            raise ValueError("قيم مجدول غير صالحة")
        self._base = base_seconds
        self._max_attempts = max_attempts
        self._max_delay = max_delay
        self._entries: dict[str, RetryEntry] = {}
        self._abandoned: list[str] = []

    def schedule(self, item_id: str, failed_at: float) -> float | None:
        """جدولة محاولة تالية بعد فشل. None إن أُهجر البند."""
        if not item_id:
            raise ValueError("معرف فارغ")
        e = self._entries.setdefault(item_id, RetryEntry(item_id))
        e.attempts += 1
        if e.attempts >= self._max_attempts:
            self._entries.pop(item_id, None)
            self._abandoned.append(item_id)
            return None
        delay = self._base * (2 ** (e.attempts - 1))
        delay = min(delay, self._max_delay)
        delay *= (1.0 + _deterministic_noise(item_id))
        e.next_at = failed_at + delay
        return e.next_at

    def due(self, now: float) -> list[str]:
        """البنود المستحقة الآن."""
        return sorted(i for i, e in self._entries.items() if e.next_at <= now)

    def succeed(self, item_id: str) -> bool:
        return self._entries.pop(item_id, None) is not None

    def attempts_of(self, item_id: str) -> int:
        return self._entries[item_id].attempts if item_id in self._entries else 0

    def abandoned(self) -> list[str]:
        return list(self._abandoned)

    def pending_count(self) -> int:
        return len(self._entries)

    def reset(self) -> None:
        self._entries.clear()
        self._abandoned.clear()
