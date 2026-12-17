# -*- coding: utf-8 -*-
"""تحويل رسائل خام إلى ملخص محادثة (محلي صرف).

من قائمة رسائل (مرسل، نص، طابع) إلى ملخص: آخر رسالة، عدد
غير المقروء، مشاركون، وفترة الحوار. بلا تخزين خارجي.
"""

from __future__ import annotations

from dataclasses import dataclass

_MAX_MESSAGES = 5_000
_MAX_TEXT_PREVIEW = 80


@dataclass(frozen=True)
class RawMessage:
    """رسالة خام: مرسل، نص، طابع، مقروءة، لي."""

    sender: str
    text: str
    at: float
    read: bool = True
    mine: bool = False


@dataclass(frozen=True)
class ThreadSummary:
    """ملخص محادثة: آخر رسالة، غير مقروء، مشاركون، فترة."""

    last_text: str
    last_at: float
    last_mine: bool
    unread_count: int
    participants: tuple[str, ...]
    span_seconds: float


def summarize_thread(messages: list[RawMessage]) -> ThreadSummary | None:
    """ملخص قائمة رسائل: None للقائمة الفارغة أو الفاسدة."""
    if not messages:
        return None
    if len(messages) > _MAX_MESSAGES:
        raise ValueError("عدد رسائل يتجاوز الحد")
    cleaned = [m for m in messages if m.sender and m.text]
    if not cleaned:
        return None
    ordered = sorted(cleaned, key=lambda m: m.at)
    last = ordered[-1]
    participants = tuple(sorted({m.sender for m in ordered}))
    span = ordered[-1].at - ordered[0].at
    if span < 0:
        raise ValueError("فترة سالبة")
    unread = sum(1 for m in ordered if not m.read and not m.mine)
    preview = last.text[:_MAX_TEXT_PREVIEW]
    if len(last.text) > _MAX_TEXT_PREVIEW:
        preview += "…"
    return ThreadSummary(
        last_text=preview,
        last_at=last.at,
        last_mine=last.mine,
        unread_count=unread,
        participants=participants,
        span_seconds=span,
    )


def sort_threads(threads: list[tuple[str, ThreadSummary]], unread_first: bool = True) -> list[str]:
    """ترتيب معرفات المحادثات: غير المقروء أولًا ثم الأحدث."""
    def key(item: tuple[str, ThreadSummary]) -> tuple[int, float]:
        tid, s = item
        unread_rank = 0 if (unread_first and s.unread_count > 0) else 1
        return (unread_rank, -s.last_at)
    return [tid for tid, _ in sorted(threads, key=key)]
