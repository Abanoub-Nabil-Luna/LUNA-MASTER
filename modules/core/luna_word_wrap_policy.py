# -*- coding: utf-8 -*-
"""سياسة لف الأسطر (S-ADJ) — كسر عند حدود الكلمات حتمي.

عرض النص الثابت يحتاج لفًا متوقعًا؛ هذه السياسة تكسر الأسطر
عند حدود الكلمات بعرض معلن، وتكسر الكلمة الطويلة قسريًا،
وتحافظ على الأسطر الفارغة الأصلية — بلا ساعة ولا I/O.

العقد:
- العرض: 20-200 محرف — خارج المدى ⇒ خطأ صريح.
- الكلمة الأطول من العرض تُكسر قسريًا بالعرض.
- النص غير نصي ⇒ خطأ؛ النتيجة قائمة أسطر + عدّاد الكلمات.
"""
from __future__ import annotations

__all__ = ["WordWrapPolicy", "WrapError", "MIN_WIDTH", "MAX_WIDTH"]


MIN_WIDTH = 20
MAX_WIDTH = 200


class WrapError(ValueError):
    """لف أسطر تالف — رسائل عربية."""


class WordWrapPolicy:
    """لافّ أسطر عند حدود الكلمات — حتمي."""

    def __init__(self, width: object = 80) -> None:
        if not isinstance(width, int) or isinstance(width, bool) \
                or not (MIN_WIDTH <= width <= MAX_WIDTH):
            raise WrapError(f"العرض بين {MIN_WIDTH} و{MAX_WIDTH}: {width!r}")
        self._width = width

    @property
    def width(self) -> int:
        return self._width

    @staticmethod
    def _hard_split(word: str, width: int) -> "list":
        """يكسر كلمة أطول من العرض إلى قطع بالعرض بالضبط."""
        return [word[start:start + width] for start in range(0, len(word), width)]

    def wrap(self, text: object) -> "dict":
        """يلف نصًا — يعيد الأسطر وعدّاد الكلمات والأسطر المكسورة قسريًا."""
        if not isinstance(text, str):
            raise WrapError("النص سلسلة")
        lines: "list" = []
        words_count = 0
        force_broken = 0
        for original in text.split("\n"):
            if not original.strip():
                lines.append("")
                continue
            current = ""
            for word in original.split():
                words_count += 1
                while len(word) > self._width:
                    if current:
                        lines.append(current)
                        current = ""
                    lines.append(word[:self._width])
                    word = word[self._width:]
                    force_broken += 1
                candidate = f"{current} {word}".strip()
                if len(candidate) <= self._width:
                    current = candidate
                else:
                    lines.append(current)
                    current = word
            if current:
                lines.append(current)
        return {"lines": lines, "words": words_count,
                "force_broken": force_broken, "width": self._width}
