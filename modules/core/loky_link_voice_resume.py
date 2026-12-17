# -*- coding: utf-8 -*-
"""مواضع استئناف تشغيل الصوت (جانب الخادم المحلي): حفظ موضع
إيقاف لكل مقطع بسقف LRU، قرار استئناف أو بدء من أول (ذيل
قصير يُهمل)، ومسح عند الإتمام — محلي 127.0.0.1 فقط، بلا
شبكة ولا مشغّل فعلي من هنا. نظام #21.
"""
from __future__ import annotations

from collections import OrderedDict
from typing import Dict, List, Optional


class VoiceResumeLedger:
    """دفتر مواضع الاستئناف للمقاطع الصوتية."""

    def __init__(self, max_entries: int = 20, tail_ignore_ms: int = 2_000):
        if max_entries < 1:
            raise ValueError("سقف إدخالات موجب")
        if tail_ignore_ms < 0:
            raise ValueError("ذيل غير سالب")
        self._max = max_entries
        self._tail = tail_ignore_ms
        self._pos: "OrderedDict[str, int]" = OrderedDict()

    def save(self, voice_id: str, position_ms: int, duration_ms: int) -> bool:
        """حفظ موضع؛ الإتمام يحذف الإدخال ويعيد False."""
        if not voice_id.strip():
            raise ValueError("معرف المقطع مطلوب")
        if position_ms < 0 or duration_ms <= 0:
            raise ValueError("أزمنة صالحة")
        if position_ms >= duration_ms:
            self._pos.pop(voice_id, None)
            return False
        if voice_id not in self._pos and len(self._pos) >= self._max:
            self._pos.popitem(last=False)
        self._pos[voice_id] = position_ms
        return True

    def resume_at(self, voice_id: str) -> int:
        """موضع الاستئناف: المحفوظ إن تجاوز الذيل وإلا 0."""
        p = self._pos.get(voice_id)
        if p is None or p <= self._tail:
            return 0
        return p

    def has_resume(self, voice_id: str) -> bool:
        return self.resume_at(voice_id) > 0

    def mark_finished(self, voice_id: str) -> bool:
        return self._pos.pop(voice_id, None) is not None

    def pending_resumes(self) -> List[str]:
        """المقاطع ذات نقاط استئناف فعلية."""
        return [vid for vid in self._pos if self.resume_at(vid) > 0]

    def count(self) -> int:
        return len(self._pos)

    def clear(self) -> int:
        n = len(self._pos)
        self._pos.clear()
        return n
