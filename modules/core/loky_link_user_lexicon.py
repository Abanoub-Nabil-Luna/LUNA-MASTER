# -*- coding: utf-8 -*-
"""قاموس المستخدم المحلي: كلمات يعرفها المستخدم يجب ألا
يقترح عليها التصحيح (أسماء، مصطلحات)، مع إضافة/إزالة
وسقوف وحماية من التكرار — محلي 127.0.0.1 فقط، لا شبكة
ولا أسرار. نظام #21.
"""
from __future__ import annotations

from typing import Dict, List, Optional


class UserLexicon:
    """مخزن كلمات المستخدم بحد ودور تقادم (الأقدم استخدامًا يُطرد)."""

    def __init__(self, max_words: int = 500):
        if max_words < 10:
            raise ValueError("حد القاموس معقول على الأقل")
        self._max = max_words
        # كلمة → عدد مرات الإحالة (لترتيب الحذف الأقل استخدامًا)
        self._words: Dict[str, int] = {}

    @staticmethod
    def _clean(word: str) -> str:
        return " ".join(str(word).split())

    def add(self, word: str) -> bool:
        """إضافة كلمة (2..30 حرفًا بعد التنظيف). تكرار يرفع الاستخدام."""
        w = self._clean(word)
        if not (2 <= len(w) <= 30):
            return False
        if w in self._words:
            self._words[w] += 1
            return False
        while len(self._words) >= self._max:
            lru = min(self._words.items(), key=lambda kv: kv[1])[0]
            del self._words[lru]
        self._words[w] = 1
        return True

    def remove(self, word: str) -> bool:
        """إزالة كلمة؛ True إن وُجدت."""
        w = self._clean(word)
        if w in self._words:
            del self._words[w]
            return True
        return False

    def knows(self, word: str) -> bool:
        """هل الكلمة معروفة؟ (الإحالة ترفع ترتيب البقاء)"""
        w = self._clean(word)
        if w in self._words:
            self._words[w] += 1
            return True
        return False

    def known_words(self) -> List[str]:
        """الكلمات مرتبة: الأكثر إحالة أولًا (لعرض الإدارة)."""
        return [w for w, _ in sorted(self._words.items(),
                                     key=lambda kv: (-kv[1], kv[0]))]

    def should_skip_suggestion(self, word: str) -> bool:
        """لحارس الأخطاء: هل نتخطى اقتراح تصحيح لهذه الكلمة؟"""
        return self._clean(word) in self._words

    def merge_bulk(self, words: List[str]) -> int:
        """دمج قائمة (مثل استيراد من نسخة احتياطية) — يعيد المضاف جديدًا."""
        added = 0
        for w in words:
            if self.add(w):
                added += 1
        return added

    def size(self) -> int:
        return len(self._words)

    def clear(self) -> int:
        """تفريغ كامل — يعيد عدد المحذوف (خصوصية)."""
        n = len(self._words)
        self._words.clear()
        return n
