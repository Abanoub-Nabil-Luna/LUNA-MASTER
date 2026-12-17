# -*- coding: utf-8 -*-
"""اتفاقيات حالة النص (S-ADJ) — كشف وتحويل أنماط التسمية.

المعرفات تتعدد أنماطها (snake/kebab/camel/Pascal)؛ هذه
الوحدة تكشف النمط وتحول بينه للمعرفات اللاتينية، وتترك
المحارف غير اللاتينية كلمات مستقلة — حتمية بلا I/O.

العقد:
- الكشف: نمط واحد مطابق وإلا unknown — الفارغ ⇒ خطأ.
- التحويل: إلى أي نمط من الأربعة؛ tokens من الفصل بـ _ - وحروف
  الكبيرة الداخلية؛ الأرقام تلاحق الكلمة السابقة.
- الإدخال غير نصي/المعرف المختلط غير المدعوم ⇒ خطأ صريح.
"""
from __future__ import annotations

__all__ = ["TextCaseConventions", "CaseError", "STYLES"]


STYLES = ("snake", "kebab", "camel", "pascal")


class CaseError(ValueError):
    """نمط نص تالف — رسائل عربية."""


class TextCaseConventions:
    """كشف وتحويل أنماط حالة المعرفات — حتمي."""

    @staticmethod
    def detect(text: object) -> str:
        """يكشف النمط: snake/kebab/camel/pascal/unknown."""
        if not isinstance(text, str):
            raise CaseError(f"النص سلسلة: {text!r}")
        stripped = text.strip()
        if not stripped:
            raise CaseError("النص فارغ")
        if " " in stripped or any(ord(char) < 33 for char in stripped):
            raise CaseError("المعرف بلا فراغات")
        has_underscore = "_" in stripped
        has_dash = "-" in stripped
        if has_underscore and has_dash:
            return "unknown"
        if has_underscore:
            parts = [part for part in stripped.split("_") if part]
            if all(part and part == part.lower() for part in parts):
                return "snake"
            return "unknown"
        if has_dash:
            parts = [part for part in stripped.split("-") if part]
            if all(part and part == part.lower() for part in parts):
                return "kebab"
            return "unknown"
        if stripped.islower():
            return "camel" if False else "unknown"
        if stripped[0].isupper() and stripped[1:].islower():
            return "pascal" if len(stripped) > 1 and any(c.isupper() for c in stripped[1:]) else "single"
        if stripped[0].islower() and any(char.isupper() for char in stripped[1:]):
            return "camel"
        if stripped[0].isupper() and any(char.isupper() for char in stripped[1:]):
            return "pascal"
        return "unknown"

    @staticmethod
    def to_tokens(text: object) -> "list":
        """يفكك معرفًا إلى كلمات — أنماط الأربعة المدعومة."""
        style = TextCaseConventions.detect(text)
        if style not in STYLES:
            raise CaseError(f"نمط غير مدعوم للتفكيك: {style}")
        stripped = text.strip()
        if style in ("snake", "kebab"):
            separator = "_" if style == "snake" else "-"
            return [part.lower() for part in stripped.split(separator) if part]
        tokens: "list" = []
        current = []
        for char in stripped:
            if char.isupper() and current:
                tokens.append("".join(current).lower())
                current = [char]
            else:
                current.append(char)
        if current:
            tokens.append("".join(current).lower())
        return tokens

    @staticmethod
    def convert(text: object, target: object) -> str:
        """يحول معرفًا إلى نمط هدف — التالف يرفض."""
        if target not in STYLES:
            raise CaseError(f"نمط هدف غير معروف: {target!r}")
        tokens = TextCaseConventions.to_tokens(text)
        if target == "snake":
            return "_".join(tokens)
        if target == "kebab":
            return "-".join(tokens)
        if target == "camel":
            return tokens[0] + "".join(word.capitalize() for word in tokens[1:])
        return "".join(word.capitalize() for word in tokens)
