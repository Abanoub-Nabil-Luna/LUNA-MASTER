# -*- coding: utf-8 -*-
"""اقتباسات الردود (جانب الخادم المحلي): توليد قصاصة آمنة
ومكبوتة للرسالة المرَدّ عليها، حدود نافذة القفز، ومنع
اقتباسات متسلسلة (رد على رد على رد) بعمق واحد فقط — محلي
127.0.0.1 فقط، لا شبكة ولا أسرار. نظام #21.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List, Optional


@dataclass(frozen=True)
class ReplyQuote:
    message_id: str
    snippet: str
    depth: int   # 1 = رد مباشر


class ReplyQuoteBuilder:
    """باني اقتباسات الردود بحدود صارمة."""

    def __init__(self, snippet_cap: int = 80, max_depth: int = 1):
        if snippet_cap < 10 or max_depth < 1:
            raise ValueError("حدود غير منطقية")
        self._cap = snippet_cap
        self._max_depth = max_depth

    def snippet_of(self, text: str) -> str:
        """قصاصة مسطحة: أسطر/جدولة → فراغ، ضغط متكرر، سقف بحذف."""
        flat = re.sub(r"\s+", " ", str(text)).strip()
        if len(flat) > self._cap:
            return flat[: self._cap - 1] + "…"
        return flat

    def build(self, message_id: str, text: str, depth: int = 1) -> ReplyQuote:
        """بناء اقتباس رد بعمق محصور."""
        if not message_id.strip():
            raise ValueError("معرف الرسالة مطلوب")
        if depth < 1 or depth > self._max_depth:
            raise ValueError("عمق رد خارج الحد: " + str(depth))
        return ReplyQuote(message_id, self.snippet_of(text), depth)

    def strip_nested(self, text: str) -> str:
        """إزالة سطر «ردًا على …:» الموروث من رسالة مُقتبَسة."""
        lines = [ln for ln in str(text).splitlines()
                 if not ln.strip().startswith("ردًا على")]
        return "\n".join(lines)

    def bar_text(self, quote: ReplyQuote, author: str) -> str:
        """سطر المعاينة فوق حقل الإدخال."""
        who = author.strip() or "مجهول"
        return "ردًا على " + who + ": " + quote.snippet

    def can_render(self, quotes: List[ReplyQuote]) -> bool:
        """هل سلسلة اقتباسات قابلة للعرض؟ (لا تتجاوز العمود)"""
        return len(quotes) <= self._max_depth and \
            all(q.depth == i + 1 for i, q in enumerate(quotes))
