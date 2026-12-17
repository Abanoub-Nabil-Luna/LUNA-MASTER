# -*- coding: utf-8 -*-
"""مُقيّد الوتيرة (S-ADJ) — قرار سماح حتمي فوق نافذة منزلقة مسجّلة.

الواجهة تضرب الخادم بنداءات متلاحقة؛ هذا المُقيّد يقرر السماح أو
الانتظار بنافذة منزلقة على طوابع مسجلة مرّرت من الخارج — لا ساعة
داخلية ولا حالة شبكة، والقرار قابل لإعادة الإنتاج حرفيًا.

العقد:
- سياسة: {window_seconds ≥ 1, max_calls ≥ 1}.
- القرار: عدد النداءات داخل (now - window, now] أقل من الحد ⇒ سماح.
- الطوابع غير القابلة للتحليل تُتخطى وتُحصى في skipped (لا صمت ولا انهيار).
- السماح لا يُسجّل هنا — المسجّل فوقه؛ هذه الوحدة نقية الحساب.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Sequence

from modules.core.veio_event_query import parse_ts

__all__ = ["ThrottleError", "WindowPolicy", "ThrottleDecision", "evaluate_window"]


class ThrottleError(ValueError):
    """سياسة وتيرة غير صالحة — رسائل عربية صريحة."""


@dataclass(frozen=True)
class WindowPolicy:
    """نافذة منزلقة: ثوانٍ + سقف نداءات داخلها."""

    window_seconds: int
    max_calls: int

    def __post_init__(self) -> None:
        if not isinstance(self.window_seconds, int) or isinstance(self.window_seconds, bool) or self.window_seconds < 1:
            raise ThrottleError(f"window_seconds عدد صحيح ≥ 1: {self.window_seconds!r}")
        if not isinstance(self.max_calls, int) or isinstance(self.max_calls, bool) or self.max_calls < 1:
            raise ThrottleError(f"max_calls عدد صحيح ≥ 1: {self.max_calls!r}")


@dataclass(frozen=True)
class ThrottleDecision:
    """قرار سماح مبرر: الحالة + عدد النافذة + ما تخطاه التحليل."""

    allowed: bool
    window_count: int
    oldest_in_window: str
    skipped: int

    def to_dict(self) -> dict:
        return {"allowed": self.allowed, "window_count": self.window_count,
                "oldest_in_window": self.oldest_in_window, "skipped": self.skipped}


def evaluate_window(
    past_timestamps: Iterable,
    now_iso: str,
    policy: WindowPolicy,
) -> ThrottleDecision:
    """يقرر سماح نداء الآن ضد سجل الأزمنة السابقة — حتمي بالكامل."""
    if not isinstance(policy, WindowPolicy):
        raise ThrottleError("السياسة ليست WindowPolicy")
    now = parse_ts(now_iso)
    if now is None:
        raise ThrottleError(f"طابع الآن غير صالح: {now_iso!r}")
    window_start = now.timestamp() - policy.window_seconds

    window_count = 0
    skipped = 0
    oldest: object = None
    for raw in past_timestamps:
        stamp = parse_ts(raw)
        if stamp is None:
            skipped += 1
            continue
        seconds = stamp.timestamp()
        if window_start < seconds <= now.timestamp():
            window_count += 1
            if oldest is None or seconds < oldest[0]:
                oldest = (seconds, stamp.isoformat())

    return ThrottleDecision(
        allowed=window_count < policy.max_calls,
        window_count=window_count,
        oldest_in_window=str(oldest[1]) if oldest else "",
        skipped=skipped,
    )
