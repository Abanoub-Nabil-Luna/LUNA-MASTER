# -*- coding: utf-8 -*-
"""سياسة حجب البيانات (S-ADJ) — إخفاء الحساس قبل ظهوره في سجلات.

السجلات تُشارك أحيانًا للتشخيص؛ هذه السياسة تحجب الأنماط الحساسة
(إيميلات، أرقام هواتف، أرقام بطاقات، مفاتيح) بصورة موحدة معلنة
مع عدّ لكل نوع — حتمية وبلا I/O، ولا تعدل إلا المطابق.

العقد:
- الأنماط: إيميل، هاتف عربي/دولي، بطاقة 13-19 رقمًا (مع فواصل)، مفتاح طويل.
- البديل موحد: [محجوب] — قابل للعدّ والفحص.
- رقم بطاقة يُحجب احتياطًا حتى لو لم يكن Luhn صحيحًا (تشديد مقصود).
- النص الفارغ يمر كما هو؛ النتيجة تحمل عدّ كل نوع.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

__all__ = ["RedactionResult", "redact_text", "REDACTED_MARK"]

REDACTED_MARK = "[محجوب]"

_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_PHONE_RE = re.compile(r"(?:\+?\d{1,3}[\s-]?)?(?:0?5\d[\s-]?\d{3}[\s-]?\d{3}|0\d{8,9})")
_CARD_RE = re.compile(r"\b(?:\d[ -]?){13,19}\b")
_KEY_RE = re.compile(r"(?i)\b(?:sk|pk|api)[-_]?[a-z0-9]{20,}\b")


@dataclass(frozen=True)
class RedactionResult:
    """نتيجة حجب: النص + عدادات الأنماط."""

    text: str
    counts: dict = field(default_factory=dict)

    @property
    def total(self) -> int:
        return sum(self.counts.values())

    def to_dict(self) -> "dict":
        return {"text": self.text, "counts": dict(self.counts), "total": self.total}


def redact_text(text: object) -> RedactionResult:
    """يحجب الأنماط الحساسة — عدّ لكل نوع، حتمية كاملة."""
    if not isinstance(text, str):
        raise ValueError("النص مطلوب")
    counts: "dict" = {"email": 0, "phone": 0, "card": 0, "key": 0}
    current = text

    current = _EMAIL_RE.sub(REDACTED_MARK, current)
    current = _KEY_RE.sub(lambda match: _note_key(counts), current)

    def card_repl(match: "re.Match") -> str:
        digits = re.sub(r"\D", "", match.group(0))
        if 13 <= len(digits) <= 19:
            counts["card"] += 1
            return REDACTED_MARK
        return match.group(0)
    current = _CARD_RE.sub(card_repl, current)

    current = _PHONE_RE.sub(lambda match: _note_phone(counts), current)
    return RedactionResult(text=current, counts=counts)


def _note_key(counts: "dict") -> str:
    counts["key"] += 1
    return REDACTED_MARK


def _note_phone(counts: "dict") -> str:
    counts["phone"] += 1
    return REDACTED_MARK
