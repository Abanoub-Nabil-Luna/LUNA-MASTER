# -*- coding: utf-8 -*-
"""اقتراحات البحث: يكمل استعلام المستخدم من سجل بحثه السابق
وكلمات عالية التكرار في محادثاته — محلي بالكامل 127.0.0.1،
بلا شبكة ولا أسرار. نظام #21 (communication_manager).
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Tuple


class SearchSuggester:
    """مرشح إكمالات بحث محلي بالبادئة والتردد والحداثة."""

    def __init__(self, max_suggestions: int = 8, min_prefix: int = 2,
                 history_ttl_days: int = 90):
        if max_suggestions < 1:
            raise ValueError("الحد الأقصى موجب")
        if min_prefix < 1:
            raise ValueError("أقل بادئة موجبة")
        if history_ttl_days < 1:
            raise ValueError("صلاحية السجل بالأيام موجبة")
        self._max = max_suggestions
        self._min_prefix = min_prefix
        self._ttl = timedelta(days=history_ttl_days)
        self._history: Dict[str, datetime] = {}
        self._vocab: Counter = Counter()

    # ——— الإدخال ———

    def record_query(self, query: str, now: datetime) -> None:
        """تسجيل استعلام أُرسل فعلًا (يُقص إلى 80 حرفًا)."""
        if now.tzinfo is None:
            now = now.replace(tzinfo=timezone.utc)
        q = query.strip()[:80]
        if len(q) < self._min_prefix:
            return
        self._history[q] = now

    def learn_terms(self, text: str) -> int:
        """تعلم كلمات من نص رسالة للإكمال غير التاريخي."""
        learned = 0
        for word in text.split():
            w = word.strip().strip('،,.!؟؟:؛')
            if len(w) >= 3:
                self._vocab[w] += 1
                learned += 1
        return learned

    # ——— الاقتراح ———

    def suggest(self, prefix: str, now: datetime) -> List[Tuple[str, str]]:
        """أفضل إكمالات: (الاقتراح، المصدر) مرتبة بالتردد ثم الحداثة."""
        if now.tzinfo is None:
            now = now.replace(tzinfo=timezone.utc)
        p = prefix.strip()
        if len(p) < self._min_prefix:
            return []
        candidates: List[Tuple[str, str, int, datetime]] = []
        cutoff = now - self._ttl
        for q, when in self._history.items():
            if when >= cutoff and q.startswith(p) and q != p:
                candidates.append((q, "سجل", 1_000_000, when))
        for word, freq in self._vocab.items():
            if word.startswith(p):
                candidates.append((word, "مفردات", freq, datetime.min.replace(tzinfo=timezone.utc)))
        seen = set()
        out: List[Tuple[str, str]] = []
        for term, src, key1, key2 in sorted(candidates, key=lambda t: (-t[2], -t[3].timestamp() if t[3].tzinfo else 0, t[0])):
            if term in seen:
                continue
            seen.add(term)
            out.append((term, src))
            if len(out) >= self._max:
                break
        return out

    def drop_older_than(self, now: datetime) -> int:
        """تنظيف سجل أقدم من فترة الصلاحية — يعيد المحذوف."""
        if now.tzinfo is None:
            now = now.replace(tzinfo=timezone.utc)
        cutoff = now - self._ttl
        stale = [q for q, when in self._history.items() if when < cutoff]
        for q in stale:
            del self._history[q]
        return len(stale)

    def history_size(self) -> int:
        return len(self._history)
