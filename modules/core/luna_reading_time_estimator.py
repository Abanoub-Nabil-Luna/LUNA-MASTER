# -*- coding: utf-8 -*-
"""مقدّر زمن القراءة (S-ADJ) — كلمات/دقيقة معلنة حتمي.

شريط المقال يحتاج «دقائق قراءة»؛ هذا المقدّر يحسبها من عدد
كلمات النص بمعدل معلن (افتراضي عربي 180)، بتقسيم ceil —
حتمي بلا ساعة ولا I/O.

العقد:
- المعدل: 100-400 كلمة/دقيقة — خارج المدى ⇒ خطأ صريح.
- العد: كلمات بفصل الفراغات؛ 0 كلمات ⇒ 0 دقيقة؛ ceil رياضي
  (بلا مكتبة وقت): (كلمات + معدل - 1) // معدل.
- النص غير نصي ⇒ خطأ؛ الأرقام وحدها تُعد كلمات.
"""
from __future__ import annotations

__all__ = ["ReadingTimeEstimator", "ReadingError", "MIN_WPM", "MAX_WPM", "DEFAULT_WPM"]


MIN_WPM = 100
MAX_WPM = 400
DEFAULT_WPM = 180


class ReadingError(ValueError):
    """معدل قراءة تالف — رسائل عربية."""


class ReadingTimeEstimator:
    """مقدّر زمن قراءة — حتمي بالكامل."""

    def __init__(self, wpm: object = DEFAULT_WPM) -> None:
        if not isinstance(wpm, int) or isinstance(wpm, bool) \
                or not (MIN_WPM <= wpm <= MAX_WPM):
            raise ReadingError(f"المعدل بين {MIN_WPM} و{MAX_WPM} كلمة/دقيقة: {wpm!r}")
        self._wpm = wpm

    @property
    def wpm(self) -> int:
        return self._wpm

    @staticmethod
    def count_words(text: object) -> int:
        """يعدّ كلمات نص — غير نصي ⇒ خطأ."""
        if not isinstance(text, str):
            raise ReadingError("النص سلسلة")
        return len(text.split())

    def estimate(self, text: object) -> "dict":
        """يقدّر زمن قراءة نص — دقائق ceil + ثوانٍ تقديرية."""
        words = self.count_words(text)
        minutes = (words + self._wpm - 1) // self._wpm
        seconds_total = words * 60 // self._wpm
        return {"words": words, "minutes": minutes,
                "seconds_total": seconds_total, "wpm": self._wpm}

    def estimate_many(self, texts: object) -> "dict":
        """يقدّر نصوصًا متعددة بمجموعها — التالف يرفض الكل."""
        if not isinstance(texts, (list, tuple)):
            raise ReadingError("النصوص قائمة")
        total_words = 0
        for text in texts:
            total_words += self.count_words(text)
        minutes = (total_words + self._wpm - 1) // self._wpm
        return {"texts": len(texts), "words": total_words,
                "minutes": minutes, "wpm": self._wpm}
