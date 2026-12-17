# -*- coding: utf-8 -*-
"""محدد الوتيرة الصلب (S-ADJ) — قاطع مباشر بحدود ثابتة لا نافذة.

عكس المُقيّد المنزلق الذي يقرر لكل نداء، هذا القاطع يعلن حدودًا
صلبة مسبقًا (نافذة تقويمية ثابتة) ويصدر «تذاكر» مرقّمة داخل كل نافذة:
النافذة تمتلئ ⇒ الرفض مع موعد النافذة القادمة — حتمي من الطوابع الممرّة.

العقد:
- النافذة ثابتة البدايات (epoch floor) — لا انزلاق: floor(ts / window) * window.
- تذكرة = (window_start, index)؛ السقف ثابت لكل نافذة.
- الرفض يعيد next_window_start — لا انتظار ولا نوم هنا.
- السجلات بترتيب الطوابع؛ الطوابع التالفة تُرفض صراحة (لا تخطي هنا).
"""
from __future__ import annotations

from dataclasses import dataclass

from modules.core.veio_event_query import parse_ts

__all__ = ["RateLimitError", "HardLimiter", "TicketDecision"]


class RateLimitError(ValueError):
    """حد وتيرة غير صالح — رسائل عربية صريحة."""


@dataclass(frozen=True)
class TicketDecision:
    """قرار تذكرة: مسموح/مرفوض + رقم التذكرة داخل النافذة + موعد التجديد."""

    granted: bool
    window_start: str
    index: int
    next_window_start: str

    def to_dict(self) -> dict:
        return {"granted": self.granted, "window_start": self.window_start,
                "index": self.index, "next_window_start": self.next_window_start}


class HardLimiter:
    """قاطع نوافذ ثابتة: سقف نداءات لكل نافذة زمنية معلنة."""

    def __init__(self, window_seconds: int, max_per_window: int) -> None:
        if not isinstance(window_seconds, int) or isinstance(window_seconds, bool) or not (1 <= window_seconds <= 86400):
            raise RateLimitError(f"طول النافذة بين 1 و86400 ثانية: {window_seconds!r}")
        if not isinstance(max_per_window, int) or isinstance(max_per_window, bool) or not (1 <= max_per_window <= 10_000):
            raise RateLimitError(f"سقف النافذة بين 1 و10000: {max_per_window!r}")
        self._window = window_seconds
        self._cap = max_per_window

    def _floor(self, epoch: float) -> int:
        return int(epoch // self._window) * self._window

    def decide(self, now_iso: str, used_in_window: int) -> TicketDecision:
        """يقرر تذكرة الآن حسب العدد المستهلك في النافذة الحالية."""
        now = parse_ts(now_iso)
        if now is None:
            raise RateLimitError(f"طابع زمن غير صالح: {now_iso!r}")
        if not isinstance(used_in_window, int) or isinstance(used_in_window, bool) or used_in_window < 0:
            raise RateLimitError(f"عدد مستهلك غير صالح: {used_in_window!r}")
        start_epoch = self._floor(now.timestamp())
        next_epoch = start_epoch + self._window
        from datetime import timezone
        window_start = parse_ts(
            __import__("datetime").datetime.fromtimestamp(start_epoch, tz=timezone.utc)
            .strftime("%Y-%m-%dT%H:%M:%S+00:00"))
        next_start = parse_ts(
            __import__("datetime").datetime.fromtimestamp(next_epoch, tz=timezone.utc)
            .strftime("%Y-%m-%dT%H:%M:%S+00:00"))
        granted = used_in_window < self._cap
        return TicketDecision(
            granted=granted,
            window_start=window_start.isoformat() if window_start else "",
            index=used_in_window + 1 if granted else 0,
            next_window_start=next_start.isoformat() if next_start else "",
        )


def classify_log(timestamps: "list", limiter: HardLimiter) -> dict:
    """يمر على سجل طوابع ويعيد توزيع القرارات — التالف يُعلن لا يُتخطى."""
    if not isinstance(timestamps, list):
        raise RateLimitError("السجل ليست قائمة")
    granted = 0
    denied = 0
    per_window: dict = {}
    invalid: list = []
    counts: dict = {}
    for raw in timestamps:
        stamp = parse_ts(raw)
        if stamp is None:
            invalid.append(str(raw))
            continue
        start = limiter._floor(stamp.timestamp())
        counts[start] = counts.get(start, 0) + 1
    for start in sorted(counts):
        decision = limiter.decide(
            __import__("datetime").datetime.fromtimestamp(start, tz=__import__("datetime").timezone.utc)
            .strftime("%Y-%m-%dT%H:%M:%S+00:00"),
            counts[start],
        )
        key = decision.window_start
        per_window[key] = {"count": counts[start], "denied": max(0, counts[start] - limiter._cap)}
        granted += min(counts[start], limiter._cap)
        denied += max(0, counts[start] - limiter._cap)
    return {"granted": granted, "denied": denied, "per_window": per_window, "invalid": invalid}
