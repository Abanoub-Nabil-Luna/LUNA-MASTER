# -*- coding: utf-8 -*-
"""تقدير عدّ التوكنات (S-ADJ) — تقدير خالص قبل إرسال نص لموديل.

قبل إرسال سياق لموديل نحتاج تقدير الحجم؛ هذا العدّاد يقدّر التوكنات
بقاعدة معلنة (4 محارف لاتيني/توكن، ~2.5 للعربي، ~3 لأخرى)، مع حد
أقصى ونصائح قصّ — تقدير صريح لا وهم دقة، حتمي وبلا I/O.

العقد:
- التقدير: لكل فئة أحرف قاعدة معلنة؛ النتيجة عدد صحيح بأرضية.
- الأحرف: عربية/لاتينية-أرقام/أخرى — النص الفارغ ⇒ صفر (قيمة مشروعة).
- limit اختياري: تجاوزه ⇒ exceeded مع اقتراح قص بنسبة.
- النصوص المختلطة تُقسَم فئات فئات وتُقدَّر قطعة قطعة.
"""
from __future__ import annotations

import math
import re

__all__ = ["TokenEstimate", "estimate_tokens", "check_limit", "LATIN_PER_TOKEN", "ARABIC_PER_TOKEN"]

LATIN_PER_TOKEN = 4.0
ARABIC_PER_TOKEN = 2.5
OTHER_PER_TOKEN = 3.0
_ARABIC_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F\uFB50-\uFEFF]+")
_LATIN_RE = re.compile(r"[A-Za-z0-9]+")


class TokenEstimate:
    """تقدير: التوكنات + توزيع الفئات + تجاوز اختياري."""

    __slots__ = ("tokens", "arabic_chars", "latin_chars", "other_chars", "limit", "exceeded", "suggest_clip_ratio")

    def __init__(self, tokens: int, arabic_chars: int, latin_chars: int,
                 other_chars: int, limit: int, suggest_clip_ratio: float) -> None:
        self.tokens = tokens
        self.arabic_chars = arabic_chars
        self.latin_chars = latin_chars
        self.other_chars = other_chars
        self.limit = limit
        self.exceeded = limit > 0 and tokens > limit
        self.suggest_clip_ratio = suggest_clip_ratio

    def to_dict(self) -> "dict":
        return {"tokens": self.tokens, "arabic_chars": self.arabic_chars,
                "latin_chars": self.latin_chars, "other_chars": self.other_chars,
                "limit": self.limit, "exceeded": self.exceeded,
                "suggest_clip_ratio": self.suggest_clip_ratio}


def _segment_counts(text: str) -> "tuple":
    arabic = sum(len(match.group()) for match in _ARABIC_RE.finditer(text))
    latin = sum(len(match.group()) for match in _LATIN_RE.finditer(text))
    other = max(0, len(text) - arabic - latin)
    return arabic, latin, other


def estimate_tokens(text: object, limit: int = 0) -> TokenEstimate:
    """يقدّر توكنات نص — قواعد معلنة وأرضية رياضية (لا سقف خيالي)."""
    if not isinstance(text, str):
        raise ValueError("النص مطلوب")
    if not isinstance(limit, int) or isinstance(limit, bool) or limit < 0:
        raise ValueError(f"الحد عدد غير سالب: {limit!r}")
    arabic, latin, other = _segment_counts(text)
    tokens = math.floor(
        arabic / ARABIC_PER_TOKEN + latin / LATIN_PER_TOKEN + other / OTHER_PER_TOKEN
    )
    suggest = 0.0
    if limit > 0 and tokens > limit:
        suggest = round(limit / tokens, 2)
    return TokenEstimate(tokens=tokens, arabic_chars=arabic, latin_chars=latin,
                         other_chars=other, limit=limit, suggest_clip_ratio=suggest)


def check_limit(estimate: TokenEstimate, limit: int) -> "dict":
    """يفحص تقديرًا ضد حد — يعيد قرارًا مع اقتراح قص عند التجاوز."""
    if not isinstance(estimate, TokenEstimate):
        raise ValueError("المدخل ليس تقديرًا")
    if not isinstance(limit, int) or isinstance(limit, bool) or limit < 1:
        raise ValueError(f"الحد عدد موجب: {limit!r}")
    exceeded = estimate.tokens > limit
    return {
        "exceeded": exceeded,
        "margin": limit - estimate.tokens,
        "clip_ratio": round(limit / estimate.tokens, 2) if exceeded else 1.0,
    }
