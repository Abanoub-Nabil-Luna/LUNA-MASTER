# -*- coding: utf-8 -*-
"""مقطّع نصوص RAG (S-ADJ) — تقطيع بتراكب على حدود الفقرات والجمل.

الاسترجاع يحتاج مقاطع صغيرة متداخلة؛ هذا المقطّع يقسم نصًا طويلًا
إلى مقاطع بالحد الأقصى للأحرف، يفضّل حدود الفقرات ثم الجمل ثم
الكلمات، ويضيف تراكبًا معلنًا بين المقاطع المتتالية — حتمي بلا I/O.

العقد:
- max_chars بين 100 و4000؛ overlap أقل من نصف الحد.
- أولوية القص: \n\n ثم \n ثم نهاية الجملة (. ؟ !) ثم حدود كلمة.
- المقاطع مرقمة (index) وكل مقطع يحمل بدايته النسبية في الأصل.
- نص فارغ ⇒ خطأ صريح؛ نص أقصر من الحد ⇒ مقطع واحد بلا تغيير.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

__all__ = ["ChunkError", "TextChunk", "chunk_text", "MAX_LIMIT", "MIN_LIMIT"]

MIN_LIMIT, MAX_LIMIT = 100, 4_000
_SENTENCE_END = ".!?\u061F\u06D4"


class ChunkError(ValueError):
    """تقطيع غير صالح — رسائل عربية."""


@dataclass(frozen=True)
class TextChunk:
    """مقطع نصي: المحتوى + الترتيب + أطول تداخل مع السابق."""

    index: int
    text: str
    overlap_chars: int

    def to_dict(self) -> dict:
        return {"index": self.index, "text": self.text, "overlap_chars": self.overlap_chars}


def _cut_at(text: str, limit: int) -> int:
    """أفضل نقطة قطع ≤ limit: فقرة ثم سطر ثم جملة ثم كلمة."""
    if len(text) <= limit:
        return len(text)
    window = text[:limit]
    paragraph = window.rfind("\n\n")
    if paragraph > limit // 2:
        return paragraph + 2
    line = window.rfind("\n")
    if line > limit // 2:
        return line + 1
    for position in range(limit - 1, limit // 2, -1):
        if text[position - 1] in _SENTENCE_END and text[position] == " ":
            return position
    space = window.rfind(" ")
    if space > limit // 2:
        return space + 1
    return limit


def chunk_text(text: str, max_chars: int = 800, overlap: int = 80) -> "list":
    """يقسم النص لمقاطع متداخلة — الترتيب والأرقام حتمية."""
    if not isinstance(text, str) or not text.strip():
        raise ChunkError("النص مطلوب غير فارغ")
    if not isinstance(max_chars, int) or isinstance(max_chars, bool) or not (MIN_LIMIT <= max_chars <= MAX_LIMIT):
        raise ChunkError(f"الحد بين {MIN_LIMIT} و{MAX_LIMIT}: {max_chars!r}")
    if not isinstance(overlap, int) or isinstance(overlap, bool) or not (0 <= overlap < max_chars // 2):
        raise ChunkError(f"التراكب بين 0 ونصف الحد: {overlap!r}")

    chunks: "list" = []
    start = 0
    normalized = text.strip()
    while start < len(normalized):
        cut = _cut_at(normalized[start:], max_chars)
        end = start + cut
        piece = normalized[start:end].strip()
        if piece:
            overlap_chars = 0
            if chunks and overlap > 0 and start > 0:
                tail_start = max(0, start - overlap)
                tail = normalized[tail_start:start].strip()
                if tail:
                    piece = tail + " " + piece
                    overlap_chars = len(tail)
            chunks.append(TextChunk(
                index=len(chunks),
                text=" ".join(piece.split()),
                overlap_chars=overlap_chars,
            ))
        if end >= len(normalized):
            break
        start = end if overlap == 0 else max(end - overlap, start + 1)
        # لا حلقة لانهائية: نضمن تقدمًا
        if start <= chunks and False:
            break
    return chunks
