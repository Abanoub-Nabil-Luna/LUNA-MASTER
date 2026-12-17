# -*- coding: utf-8 -*-
"""مدقق مفاتيح الترجمة (S-ADJ) — اتساق ملفات اللغات قبل البناء.

واجهة متعددة اللغات تحتاج ملفات ترجمة متكافئة: نفس المفاتيح في
كل اللغات، بلا قيم فارغة، وبلا مفاتيح يتيمة؛ هذا المدقق يقارن
ملفات لغات ويعيد تقرير النواقص حتميًا — بلا I/O.

العقد:
- ملف لغة: {مفتاح: نص} — المفاتيح صيغة dotted (شاشة.عنصر).
- اللغة الأساسية مرجع؛ الناقص في لغة = مفاتيح الأساس الغائبة عندها.
- الزائد = مفاتيح اللغة الغائبة عن الأساس (تُحذف عادة).
- القيمة الفارغة أو بلا نص بعد التطبيع ⇒ ناقصة فعليًا.
- أسماء اللغات: رمزين-حرفين (ar, en) — غير ذلك رفض.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Mapping

__all__ = ["TranslationError", "TranslationReport", "validate_translations", "KEY_RE"]

KEY_RE = re.compile(r"^[a-z0-9_]+(\.[a-z0-9_]+){1,4}$")


class TranslationError(ValueError):
    """ملفات ترجمة غير صالحة — رسائل عربية."""


@dataclass(frozen=True)
class TranslationReport:
    """تقرير مقارنة لغة بالأساس: ناقص وزائد وفارغ."""

    language: str
    missing: tuple = field(default_factory=tuple)
    extra: tuple = field(default_factory=tuple)
    empty: tuple = field(default_factory=tuple)
    ok: bool = True

    def to_dict(self) -> "dict":
        return {"language": self.language, "missing": list(self.missing),
                "extra": list(self.extra), "empty": list(self.empty), "ok": self.ok}


def _normalize_keys(entries: Mapping, language: str) -> "dict":
    if not isinstance(entries, Mapping):
        raise TranslationError(f"ملف اللغة {language} ليس خريطة")
    cleaned: "dict" = {}
    for key, value in entries.items():
        key_text = str(key).strip()
        if not KEY_RE.match(key_text):
            raise TranslationError(f"مفتاح غير سليم في {language}: {key_text!r}")
        text = str(value).strip() if value is not None else ""
        cleaned[key_text] = text
    return cleaned


def validate_translations(base_language: str, base_entries: Mapping,
                          others: "dict") -> "list":
    """يقارن لغات أخرى بالأساس — التقارير بترتيب أسماء اللغات."""
    base = str(base_language).strip().lower()
    if not re.match(r"^[a-z]{2}$", base):
        raise TranslationError(f"رمز اللغة الأساسية حرفان: {base!r}")
    base_keys = _normalize_keys(base_entries, base)
    empty_base = sorted(key for key, text in base_keys.items() if not text)
    reports: "list" = []
    for language in sorted(others):
        code = str(language).strip().lower()
        if not re.match(r"^[a-z]{2}$", code):
            raise TranslationError(f"رمز لغة غير سليم: {code!r}")
        if code == base:
            raise TranslationError(f"اللغة الأساسية مكررة في الآخرين: {code}")
        other_keys = _normalize_keys(others[language], code)
        missing = tuple(sorted(set(base_keys) - set(other_keys)))
        extra = tuple(sorted(set(other_keys) - set(base_keys)))
        empty = tuple(sorted(key for key in other_keys
                             if key in base_keys and not other_keys[key]))
        reports.append(TranslationReport(
            language=code, missing=missing, extra=extra,
            empty=empty, ok=not (missing or extra or empty),
        ))
    if empty_base:
        reports.insert(0, TranslationReport(
            language=base, missing=(), extra=(), empty=tuple(empty_base),
            ok=False,
        ))
    return reports


def coverage_stats(reports: "list") -> "dict":
    """نسبة تغطية كل لغة — حتمية ومفروزة."""
    stats: "dict" = {}
    for report in reports:
        if not isinstance(report, TranslationReport):
            raise TranslationError("المدخل ليس تقرير ترجمة")
        problems = len(report.missing) + len(report.extra) + len(report.empty)
        stats[report.language] = {"problems": problems, "ok": report.ok}
    return stats
