"""Report text sanitizer: control chars, injection patterns, limits (pure).

Cleans untrusted text before it enters Arabic reports or logs: إزالة محارف
التحكم، تعطيل أنماط الحقن الشائعة، تطبيع الأسطر، وقطع بحد أقصى بعلامة
صريحة. كل قرار حتمي مُعلَّل بعدّادات تنظيف — لا نص يمر بلا حساب.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

_MAX_TEXT = 50_000
_TRUNCATION_MARKER = "…[قطع]"
_CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_CRLF_RE = re.compile(r"\r\n?")
_SHELL_INJECTION_RE = re.compile(r"\$\([^)]*\)|\x60[^\x60]*\x60|\|\|\s*\w+")
_MARKDOWN_IMAGE_RE = re.compile(r"!\[[^\]]*\]\((https?://|data:)[^)]*\)")
_HTML_TAG_RE = re.compile(r"</?\s*(script|iframe|object|embed)[^>]*>", re.IGNORECASE)


class SanitizeError(ValueError):
    """خطأ تنظيف النصوص: برمز واضح."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class SanitizeReport:
    """نتيجة تنظيف: النص النظيف وعدادات دقيقة."""

    clean: str
    removed_control_chars: int
    neutralized_patterns: int
    truncated: bool

    @property
    def changed(self) -> bool:
        return self.removed_control_chars > 0 or self.neutralized_patterns > 0 or self.truncated


def sanitize(text: str, max_length: int = 10_000) -> SanitizeReport:
    """ينظف نصًا غير موثوق: محارف تحكم، حقن، أسطر، وسقف طول."""
    if not isinstance(text, str):
        raise SanitizeError("text_invalid", "النص يجب أن يكون نصًا")
    if len(text) > _MAX_TEXT:
        raise SanitizeError("text_too_long", "النص أطول من السقف: " + str(_MAX_TEXT))
    if not isinstance(max_length, int) or isinstance(max_length, bool) or max_length < 1 or max_length > _MAX_TEXT:
        raise SanitizeError("max_length_invalid", "السقف عدد صحيح بين 1 و " + str(_MAX_TEXT))
    removed = len(_CONTROL_RE.findall(text))
    cleaned = _CONTROL_RE.sub("", text)
    normalized = _CRLF_RE.sub("\n", cleaned)
    neutralized = 0
    for pattern in (_SHELL_INJECTION_RE, _MARKDOWN_IMAGE_RE, _HTML_TAG_RE):
        found = pattern.findall(normalized)
        if found:
            neutralized += len(found)
            normalized = pattern.sub("[معطَّل]", normalized)
    truncated = False
    if len(normalized) > max_length:
        normalized = normalized[:max_length].rstrip() + _TRUNCATION_MARKER
        truncated = True
    return SanitizeReport(
        clean=normalized,
        removed_control_chars=removed,
        neutralized_patterns=neutralized,
        truncated=truncated,
    )


def sanitize_line(text: str) -> str:
    """تنظيف سطر واحد: بلا أسطر جديدة نهائيًا (لرؤوس الجداول)."""
    report = sanitize(text, max_length=2_000)
    return report.clean.replace("\n", " ")


def is_printable_arabic_safe(text: str) -> bool:
    """هل النص خالٍ من محارف التحكم وأنماط الحقن؟ فحص بلا تعديل."""
    if not isinstance(text, str):
        raise SanitizeError("text_invalid", "النص يجب أن يكون نصًا")
    if _CONTROL_RE.search(text):
        return False
    for pattern in (_SHELL_INJECTION_RE, _MARKDOWN_IMAGE_RE, _HTML_TAG_RE):
        if pattern.search(text):
            return False
    return True


def render_report(report: SanitizeReport) -> str:
    """يرندر نتيجة التنظيف عربيًا بشكل حتمي."""
    if not isinstance(report, SanitizeReport):
        raise SanitizeError("report_invalid", "المُرندَر يتطلب SanitizeReport")
    verdict = "نظيف" if not report.changed else "عولج"
    return (
        "تنظيف النص — الحكم: " + verdict
        + " | محارف محذوفة: " + str(report.removed_control_chars)
        + " | أنماط معطلة: " + str(report.neutralized_patterns)
        + " | قطع: " + ("نعم" if report.truncated else "لا")
    )


__all__ = [
    "SanitizeError",
    "SanitizeReport",
    "sanitize",
    "sanitize_line",
    "is_printable_arabic_safe",
    "render_report",
]
